"""Supervised XY homing and safe-extent walkthrough through Moonraker."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


AXES = ("x", "y")
AXIS_INDEX = {"x": 0, "y": 1}
ENDSTOP_NAME = {"x": "stepper_x", "y": "stepper_y"}
HTTP_TIMEOUT = 15
GCODE_TIMEOUT = 180
POSITION_TOLERANCE_MM = 0.05
SGTHRS_MIN = 0
SGTHRS_MAX = 255
SGTHRS_MAX_DECREMENT = 10


class MoonrakerError(RuntimeError):
    """Raised when Moonraker or Klipper cannot safely complete an operation."""


class UserCancelled(Exception):
    """Raised when the operator cancels the guided procedure."""


@dataclass(frozen=True)
class AxisBounds:
    minimum: float
    maximum: float


def _float_value(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise MoonrakerError(f"Invalid {label} reported by Klipper: {value!r}") from exc
    if not math.isfinite(result):
        raise MoonrakerError(f"Non-finite {label} reported by Klipper: {value!r}")
    return result


def coordinate_component(value: Any, axis: str) -> float:
    """Read an axis value from Klipper's list- or mapping-style Coord."""
    if axis not in AXIS_INDEX:
        raise ValueError(f"Unsupported axis: {axis}")
    if isinstance(value, Mapping):
        raw = value.get(axis)
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        index = AXIS_INDEX[axis]
        raw = value[index] if len(value) > index else None
    else:
        raw = None
    if raw is None:
        raise MoonrakerError(f"Klipper did not report a {axis.upper()} coordinate")
    return _float_value(raw, f"{axis.upper()} coordinate")


def parse_endstop_states(raw_states: Any) -> dict[str, bool]:
    """Convert Klipper query_endstops.last_query values to triggered booleans."""
    if not isinstance(raw_states, Mapping):
        raise MoonrakerError("Klipper did not report endstop states")

    states: dict[str, bool] = {}
    for name in (ENDSTOP_NAME["x"], ENDSTOP_NAME["y"]):
        if name not in raw_states:
            raise MoonrakerError(f"Klipper did not report endstop {name}")
        value = raw_states[name]
        if isinstance(value, bool):
            states[name] = value
        elif isinstance(value, (int, float)) and value in (0, 1):
            states[name] = bool(value)
        elif isinstance(value, str) and value.lower() in ("open", "triggered"):
            states[name] = value.lower() == "triggered"
        else:
            raise MoonrakerError(f"Unrecognized state for {name}: {value!r}")
    return states


def next_inward_target(
    current: float, lower_limit: float, step_mm: float, margin_mm: float
) -> float | None:
    """Return a bounded negative-direction target, or None at the guard."""
    values = (current, lower_limit, step_mm, margin_mm)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Move and limit values must be finite")
    if step_mm <= 0 or margin_mm < 0:
        raise ValueError("Step size must be positive and margin non-negative")
    guard = lower_limit + margin_mm
    if current <= guard + POSITION_TOLERANCE_MM:
        return None
    return max(current - step_mm, guard)


def format_mm(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


def build_absolute_xy_move(x: float, y: float, feed_mm_min: float) -> str:
    """Create an absolute XY-only move while preserving the caller's G-code state."""
    if not math.isfinite(feed_mm_min) or feed_mm_min <= 0:
        raise ValueError("Feed rate must be a positive finite value")
    return (
        "SAVE_GCODE_STATE NAME=HOME_EXTENTS\n"
        f"G90\nG1 X{format_mm(x)} Y{format_mm(y)} "
        f"F{format_mm(feed_mm_min)}\nM400\n"
        "RESTORE_GCODE_STATE NAME=HOME_EXTENTS MOVE=0"
    )


def build_set_sgthrs(axis: str, value: int) -> str:
    if axis not in AXES:
        raise ValueError(f"Unsupported axis: {axis}")
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not SGTHRS_MIN <= value <= SGTHRS_MAX
    ):
        raise ValueError(f"SGTHRS must be an integer from {SGTHRS_MIN} to {SGTHRS_MAX}")
    return f"SET_TMC_FIELD STEPPER=stepper_{axis} FIELD=SGTHRS VALUE={value}"


def validate_sgthrs_trial(value: int, previous_value: int | None) -> None:
    build_set_sgthrs("x", value)
    if previous_value is None:
        if value != SGTHRS_MAX:
            raise ValueError(f"The first trial must use SGTHRS={SGTHRS_MAX}")
        return
    if value > previous_value:
        raise ValueError("After the first trial, SGTHRS values must not increase")
    if previous_value - value > SGTHRS_MAX_DECREMENT:
        raise ValueError(
            f"Decrease SGTHRS by no more than {SGTHRS_MAX_DECREMENT} per trial"
        )


def candidate_sgthrs_from_successes(values: Sequence[int]) -> int | None:
    """Apply the documented one-third offset within observed good values."""
    successful = sorted(set(values))
    if len(successful) < 2:
        return None
    low, high = successful[0], successful[-1]
    return math.floor(low + (high - low) / 3.0 + 0.5)


class MoonrakerClient:
    def __init__(self, base_url: str, api_key: str | None = None):
        parsed = urlsplit(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("Moonraker URL must be an absolute http(s) URL")
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            raise ValueError("Moonraker URL must not include a path, query, or fragment")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def _request(
        self,
        method: str,
        endpoint: str,
        payload: Mapping[str, Any] | None = None,
        timeout: int = HTTP_TIMEOUT,
    ) -> Any:
        headers = {"Accept": "application/json"}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["X-Api-Key"] = self.api_key
        request = Request(
            self.base_url + endpoint,
            data=body,
            headers=headers,
            method=method,
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            response_text = exc.read().decode("utf-8", errors="replace")
            try:
                error_data = json.loads(response_text).get("error", {})
                message = error_data.get("message", response_text)
            except (AttributeError, json.JSONDecodeError):
                message = response_text or str(exc)
            raise MoonrakerError(f"Moonraker HTTP {exc.code}: {message}") from exc
        except URLError as exc:
            raise MoonrakerError(f"Could not reach Moonraker: {exc.reason}") from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise MoonrakerError("Moonraker returned an invalid JSON response") from exc

        if not isinstance(data, Mapping):
            raise MoonrakerError("Moonraker returned an unexpected response")
        if "error" in data:
            error = data["error"]
            message = error.get("message", str(error)) if isinstance(error, Mapping) else str(error)
            raise MoonrakerError(f"Moonraker error: {message}")
        if "result" not in data:
            raise MoonrakerError("Moonraker response did not contain a result")
        return data["result"]

    def printer_info(self) -> Mapping[str, Any]:
        result = self._request("GET", "/printer/info")
        if not isinstance(result, Mapping):
            raise MoonrakerError("Moonraker returned invalid printer information")
        return result

    def query_objects(self, *objects: str) -> Mapping[str, Any]:
        query = "&".join(quote(name, safe="") for name in objects)
        result = self._request("GET", f"/printer/objects/query?{query}")
        if not isinstance(result, Mapping):
            raise MoonrakerError("Moonraker returned invalid object status")
        status = result.get("status")
        if not isinstance(status, Mapping):
            raise MoonrakerError("Moonraker response did not contain object status")
        return status

    def run_gcode(self, script: str) -> None:
        self._request(
            "POST",
            "/printer/gcode/script",
            {"script": script},
            timeout=GCODE_TIMEOUT,
        )


class HomeExtentsWizard:
    def __init__(
        self,
        client: MoonrakerClient,
        step_mm: float,
        feed_mm_min: float,
        margin_mm: float,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ):
        self.client = client
        self.step_mm = step_mm
        self.feed_mm_min = feed_mm_min
        self.margin_mm = margin_mm
        self.input = input_fn
        self.output = output_fn
        self.report: dict[str, Any] = {
            "units": "mm",
            "method": "positive sensorless home plus operator-marked safe inward extent",
            "writes_config": False,
            "axes": {},
        }

    def _ready(self) -> None:
        info = self.client.printer_info()
        state = info.get("state")
        if state != "ready":
            message = info.get("state_message", "")
            raise MoonrakerError(
                f"Klipper is not ready (state={state!r}). {message}".strip()
            )

    def _toolhead(self) -> Mapping[str, Any]:
        self._ready()
        status = self.client.query_objects("toolhead").get("toolhead")
        if not isinstance(status, Mapping):
            raise MoonrakerError("Moonraker did not return toolhead status")
        return status

    def _bounds(self, status: Mapping[str, Any]) -> dict[str, AxisBounds]:
        minima = status.get("axis_minimum")
        maxima = status.get("axis_maximum")
        if minima is None or maxima is None:
            raise MoonrakerError("Klipper did not report configured axis bounds")
        bounds = {
            axis: AxisBounds(
                coordinate_component(minima, axis),
                coordinate_component(maxima, axis),
            )
            for axis in AXES
        }
        for axis, bound in bounds.items():
            if bound.maximum <= bound.minimum:
                raise MoonrakerError(f"Invalid configured limits for {axis.upper()}")
        return bounds

    def _endstops(self) -> dict[str, bool]:
        self._ready()
        self.client.run_gcode("QUERY_ENDSTOPS")
        status = self.client.query_objects("query_endstops").get("query_endstops")
        if not isinstance(status, Mapping):
            raise MoonrakerError("Moonraker did not return endstop status")
        return parse_endstop_states(status.get("last_query"))

    def _assert_axis_open(self, axis: str) -> None:
        states = self._endstops()
        name = ENDSTOP_NAME[axis]
        if states[name]:
            raise MoonrakerError(
                f"{name} reports TRIGGERED while idle. Do not home; resolve "
                "DIAG wiring/polarity first."
            )

    def _home_axis(self, axis: str) -> Mapping[str, Any]:
        self._assert_axis_open(axis)
        self.output(
            f"\nAbout to sensorlessly home {axis.upper()} only "
            f"(G28 {axis.upper()}0). Z will not be homed."
        )
        if self.input("Press Enter to home, or q to quit: ").strip().lower() == "q":
            raise UserCancelled
        self.client.run_gcode(f"G28 {axis.upper()}0\nM400")
        self._ready()
        status = self._toolhead()
        homed_axes = str(status.get("homed_axes", "")).lower()
        if axis not in homed_axes:
            raise MoonrakerError(f"Klipper did not report {axis.upper()} as homed")
        return status

    def _move_to(
        self, x: float, y: float, reason: str, current: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        bounds = self._bounds(current)
        for axis, target in (("x", x), ("y", y)):
            bound = bounds[axis]
            if target < bound.minimum or target > bound.maximum:
                raise MoonrakerError(
                    f"Refusing {axis.upper()} target {target:.3f}: outside "
                    f"Klipper limits {bound.minimum:.3f}..{bound.maximum:.3f}"
                )
        homed_axes = str(current.get("homed_axes", "")).lower()
        if not all(axis in homed_axes for axis in AXES):
            raise MoonrakerError("Refusing XY move because both axes are not homed")
        current_x = coordinate_component(current.get("position"), "x")
        current_y = coordinate_component(current.get("position"), "y")
        self.output(
            f"\n{reason}\n"
            f"Current commanded XY: ({current_x:.3f}, {current_y:.3f}) mm\n"
            f"Proposed target XY:   ({x:.3f}, {y:.3f}) mm\n"
            f"Feed: {self.feed_mm_min:.1f} mm/min. Verify the path is clear."
        )
        if self.input("Press Enter to move, or q to quit: ").strip().lower() == "q":
            raise UserCancelled
        self.client.run_gcode(build_absolute_xy_move(x, y, self.feed_mm_min))
        self._ready()
        updated = self._toolhead()
        homed_axes = str(updated.get("homed_axes", "")).lower()
        if not all(axis in homed_axes for axis in AXES):
            raise MoonrakerError("Klipper lost X/Y homing state during the move")
        actual_x = coordinate_component(updated.get("position"), "x")
        actual_y = coordinate_component(updated.get("position"), "y")
        if (
            abs(actual_x - x) > POSITION_TOLERANCE_MM
            or abs(actual_y - y) > POSITION_TOLERANCE_MM
        ):
            raise MoonrakerError(
                "Klipper's commanded position did not reach the requested "
                f"target (reported XY=({actual_x:.3f}, {actual_y:.3f}))."
            )
        self.output(
            f"Klipper commanded position is now X={actual_x:.3f}, Y={actual_y:.3f} mm. "
            "This is not independent physical position feedback."
        )
        return updated

    def _scan_axis(
        self,
        axis: str,
        start_status: Mapping[str, Any],
        bounds: Mapping[str, AxisBounds],
        homed_positions: Mapping[str, float],
    ) -> dict[str, Any]:
        other = "y" if axis == "x" else "x"
        axis_bound = bounds[axis]
        other_bound = bounds[other]
        home_position = homed_positions[axis]
        other_midpoint = (other_bound.minimum + other_bound.maximum) / 2.0
        x_target = home_position if axis == "x" else other_midpoint
        y_target = home_position if axis == "y" else other_midpoint
        status = self._move_to(
            x_target,
            y_target,
            f"Move to the {axis.upper()} extent scan line ({other.upper()} centered).",
            start_status,
        )
        current = coordinate_component(status.get("position"), axis)
        lower_guard = axis_bound.minimum + self.margin_mm
        if lower_guard >= home_position:
            raise MoonrakerError(
                f"No usable {axis.upper()} scan range remains after applying "
                f"the {self.margin_mm:g} mm software-limit margin."
            )

        result: dict[str, Any] = {
            "configured_minimum_mm": axis_bound.minimum,
            "configured_maximum_mm": axis_bound.maximum,
            "sensorless_home_coordinate_mm": home_position,
            "scan_start_coordinate_mm": current,
            "operator_marked_safe_minimum_mm": None,
            "span_from_home_to_mark_mm": None,
            "status": "incomplete",
        }
        self.output(
            f"\nWalk {axis.upper()} inward in negative coordinates. The tool will "
            f"stop at least {self.margin_mm:g} mm before Klipper's configured "
            f"minimum ({axis_bound.minimum:.3f}). Do not touch the frame."
        )
        while True:
            next_target = next_inward_target(
                current, axis_bound.minimum, self.step_mm, self.margin_mm
            )
            if next_target is None:
                result["status"] = "configured_limit_guard_reached"
                self.output(
                    f"Reached the configured software-limit guard for {axis.upper()}; "
                    "the script will not move farther."
                )
                break

            choice = self.input(
                f"At {axis.upper()}={current:.3f}. "
                f"Enter = move to {next_target:.3f}, m = mark current as the "
                "operator-selected safe minimum, q = quit: "
            ).strip().lower()
            if choice == "m":
                result["operator_marked_safe_minimum_mm"] = current
                result["span_from_home_to_mark_mm"] = home_position - current
                result["status"] = "operator_marked_safe_extent"
                break
            if choice == "q":
                result["status"] = "cancelled"
                break
            if choice:
                self.output("Enter, m, or q are the only accepted choices.")
                continue

            target_x = next_target if axis == "x" else coordinate_component(
                status.get("position"), "x"
            )
            target_y = next_target if axis == "y" else coordinate_component(
                status.get("position"), "y"
            )
            status = self._move_to(
                target_x,
                target_y,
                f"Move {self.step_mm:g} mm or less inward on {axis.upper()} only.",
                status,
            )
            current = coordinate_component(status.get("position"), axis)
            result["last_commanded_coordinate_mm"] = current
            if current <= lower_guard + POSITION_TOLERANCE_MM:
                result["status"] = "configured_limit_guard_reached"
                self.output(
                    f"Reached the configured software-limit guard for {axis.upper()}; "
                    "no more moves will be issued."
                )
                break
        return result

    def run(self) -> dict[str, Any]:
        self.output(
            "Supervised XY homing and extent walkthrough\n"
            "This tool uses the existing Klipper sensorless settings and soft limits.\n"
            "It homes X and Y separately, never homes or moves Z, never contacts "
            "the opposite hard stops, and never changes Klipper configuration.\n"
            "The reported position is commanded position, not physical feedback."
        )
        self._ready()
        if self.input(
            "Confirm the machine is clear, the X/Y DIAG endstops report open, "
            "and the emergency stop is accessible. Type HOME to continue: "
        ).strip() != "HOME":
            raise UserCancelled

        bounds = self._bounds(self._toolhead())
        initial_states = self._endstops()
        for axis in AXES:
            if initial_states[ENDSTOP_NAME[axis]]:
                raise MoonrakerError(
                    f"{ENDSTOP_NAME[axis]} is TRIGGERED at rest. Resolve it "
                    "before homing."
                )

        homed_positions: dict[str, float] = {}
        status: Mapping[str, Any] = self._toolhead()
        for axis in AXES:
            status = self._home_axis(axis)
            homed_positions[axis] = coordinate_component(
                status.get("position"), axis
            )
            self.report["axes"][axis] = {
                "sensorless_home_coordinate_mm": homed_positions[axis],
                "configured_minimum_mm": bounds[axis].minimum,
                "configured_maximum_mm": bounds[axis].maximum,
            }
            self.output(
                f"{axis.upper()} homed. Klipper reports "
                f"{axis.upper()}={homed_positions[axis]:.3f} mm."
            )

        status = self._toolhead()
        for axis in AXES:
            if axis not in str(status.get("homed_axes", "")).lower():
                raise MoonrakerError(f"{axis.upper()} lost homing state")

        for axis in AXES:
            result = self._scan_axis(axis, status, bounds, homed_positions)
            self.report["axes"][axis].update(result)
            if result["status"] == "cancelled":
                self.report["status"] = "operator_cancelled"
                break
            status = self._toolhead()

        self.report.setdefault("status", "completed")
        self.report["configured_bounds_mm"] = {
            axis: {
                "minimum": bounds[axis].minimum,
                "maximum": bounds[axis].maximum,
            }
            for axis in AXES
        }
        return self.report


class SGTHRSTuningWizard:
    def __init__(
        self,
        client: MoonrakerClient,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ):
        self.client = client
        self.input = input_fn
        self.output = output_fn
        self.report: dict[str, Any] = {
            "units": "SGTHRS register value",
            "method": "operator-scored, supervised runtime threshold trials",
            "writes_config": False,
            "axes": {},
        }

    def _ready(self) -> None:
        info = self.client.printer_info()
        state = info.get("state")
        if state != "ready":
            message = info.get("state_message", "")
            raise MoonrakerError(
                f"Klipper is not ready (state={state!r}). {message}".strip()
            )

    def _assert_endstops_open(self, axis: str) -> None:
        self.client.run_gcode("QUERY_ENDSTOPS")
        status = self.client.query_objects("query_endstops").get("query_endstops")
        if not isinstance(status, Mapping):
            raise MoonrakerError("Moonraker did not return endstop status")
        states = parse_endstop_states(status.get("last_query"))
        name = ENDSTOP_NAME[axis]
        if states[name]:
            raise MoonrakerError(
                f"{name} reports TRIGGERED while idle. Do not tune; resolve "
                "DIAG wiring/polarity first."
            )

    def _recover_after_homing_error(self, axis: str, error: MoonrakerError) -> bool:
        self.output(
            f"Klipper reported a homing error for {axis.upper()}: {error}\n"
            "Do not continue while Klipper is shut down or the carriage is at "
            "an unsafe position. Resolve the cause and, if required, use "
            "FIRMWARE_RESTART from the printer UI. The script will not restart "
            "Klipper or move the carriage."
        )
        answer = self.input(
            "After Klipper is READY and the carriage is safely repositioned, "
            "type R to continue, or q to stop: "
        ).strip().lower()
        if answer != "r":
            return False
        self._ready()
        self._assert_endstops_open(axis)
        return True

    def _tune_axis(self, axis: str) -> dict[str, Any]:
        name = ENDSTOP_NAME[axis]
        trials: list[dict[str, Any]] = []
        previous_value: int | None = None
        self.output(
            f"\nTuning {axis.upper()} only ({name}); Z will not be homed or moved.\n"
            "For every attempt, start near the center with a clear path to the "
            "positive homing limit. Remove the magnet, ball, and sand. Keep the "
            "emergency stop accessible. Start at SGTHRS 255, then reduce in "
            "small steps as needed; higher values are more sensitive."
        )

        while True:
            raw_value = self.input(
                f"{axis.upper()} SGTHRS trial (0-255; blank finishes this axis; q quits): "
            ).strip().lower()
            if raw_value == "q":
                return self._axis_result(trials, "operator_cancelled")
            if not raw_value:
                break
            try:
                value = int(raw_value)
                validate_sgthrs_trial(value, previous_value)
            except ValueError as exc:
                self.output(str(exc))
                continue

            if self.input(
                f"Confirm the carriage is safely near center, the positive "
                f"{axis.upper()} homing path is clear, and you are watching "
                f"the machine. Type HOME to set SGTHRS={value} and home "
                f"{axis.upper()} only: "
            ).strip() != "HOME":
                return self._axis_result(trials, "operator_cancelled")

            self._ready()
            self._assert_endstops_open(axis)
            self.client.run_gcode(build_set_sgthrs(axis, value))
            self._ready()
            previous_value = value

            trial: dict[str, Any] = {
                "sgthrs": value,
                "homing_command": f"G28 {axis.upper()}0",
            }
            try:
                self.client.run_gcode(f"G28 {axis.upper()}0\nM400")
                self._ready()
                toolhead = self.client.query_objects("toolhead").get("toolhead")
                if not isinstance(toolhead, Mapping):
                    raise MoonrakerError("Moonraker did not return toolhead status")
                homed_axes = str(toolhead.get("homed_axes", "")).lower()
                if axis not in homed_axes:
                    raise MoonrakerError(
                        f"Klipper did not report {axis.upper()} as homed"
                    )
                trial["klipper_reported_homed"] = True
            except MoonrakerError as exc:
                trial["klipper_reported_homed"] = False
                trial["klipper_error"] = str(exc)
                trials.append(trial)
                if not self._recover_after_homing_error(axis, exc):
                    return self._axis_result(trials, "stopped_after_klipper_error")
                continue

            while True:
                result = self.input(
                    "Observed result: g = reached homing limit with one gentle "
                    "contact; e = triggered/stopped early; h = harsh contact or "
                    "no reliable stop; q = stop tuning: "
                ).strip().lower()
                if result in ("g", "e", "h", "q"):
                    break
                self.output("Enter g, e, h, or q.")
            if result == "q":
                trials.append(trial)
                return self._axis_result(trials, "operator_cancelled")

            labels = {
                "g": "gentle_success",
                "e": "early_trigger",
                "h": "unsafe_contact_or_no_reliable_stop",
            }
            trial["operator_result"] = labels[result]
            trials.append(trial)
            if result == "h":
                self.output(
                    "Stopping threshold trials after an unsafe/no-stop result. "
                    "Investigate the cause before any further homing."
                )
                return self._axis_result(trials, "stopped_after_unsafe_result")

        return self._axis_result(trials, "operator_finished")

    @staticmethod
    def _axis_result(trials: list[dict[str, Any]], status: str) -> dict[str, Any]:
        good_values = [
            trial["sgthrs"]
            for trial in trials
            if trial.get("operator_result") == "gentle_success"
        ]
        return {
            "trials": trials,
            "operator_marked_gentle_success_values": good_values,
            "candidate_driver_SGTHRS": candidate_sgthrs_from_successes(good_values),
            "status": status,
        }

    def run(self) -> dict[str, Any]:
        self.output(
            "Supervised TMC2209 SGTHRS tuning\n"
            "This sets driver fields at runtime only. It never writes "
            "printer.cfg, homes both axes together, moves Z, or runs an "
            "automatic threshold sweep. You must assess each homing result."
        )
        self._ready()
        if self.input(
            "Confirm the machine is clear, the X/Y DIAG endstops report open, "
            "and the emergency stop is accessible. Type TUNE to continue: "
        ).strip() != "TUNE":
            raise UserCancelled

        for axis in AXES:
            self.report["axes"][axis] = self._tune_axis(axis)
            if self.report["axes"][axis]["status"] != "operator_finished":
                self.report["status"] = self.report["axes"][axis]["status"]
                break
        self.report.setdefault("status", "completed")
        return self.report


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Supervised X/Y homing, extent, and SGTHRS tools via Moonraker."
    )
    parser.add_argument(
        "--url",
        required=True,
        help="Moonraker base URL, for example http://192.168.1.50:7125",
    )
    parser.add_argument(
        "--step-mm",
        type=float,
        default=10.0,
        help="Maximum inward step per operator confirmation (default: 10 mm; max: 25 mm)",
    )
    parser.add_argument(
        "--feed-mm-min",
        type=float,
        default=300.0,
        help="Feed rate for supervised moves (default: 300 mm/min; max: 600 mm/min)",
    )
    parser.add_argument(
        "--margin-mm",
        type=float,
        default=5.0,
        help="Stop this far before the configured software minimum (default: 5 mm)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional JSON report path; an existing file will not be overwritten",
    )
    parser.add_argument(
        "--tune-sgthrs",
        action="store_true",
        help="Run supervised X/Y TMC2209 SGTHRS tuning trials instead of extent scan",
    )
    args = parser.parse_args(argv)
    if not math.isfinite(args.step_mm) or not 0 < args.step_mm <= 25:
        parser.error("--step-mm must be greater than 0 and no more than 25")
    if not math.isfinite(args.feed_mm_min) or not 0 < args.feed_mm_min <= 600:
        parser.error("--feed-mm-min must be greater than 0 and no more than 600")
    if not math.isfinite(args.margin_mm) or args.margin_mm < 0:
        parser.error("--margin-mm must be finite and non-negative")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    api_key = os.environ.get("MOONRAKER_API_KEY")
    try:
        client = MoonrakerClient(args.url, api_key=api_key)
        if args.tune_sgthrs:
            wizard = SGTHRSTuningWizard(client)
        else:
            wizard = HomeExtentsWizard(
                client,
                step_mm=args.step_mm,
                feed_mm_min=args.feed_mm_min,
                margin_mm=args.margin_mm,
            )
        report = wizard.run()
        report_json = json.dumps(report, indent=2, sort_keys=True)
        print("\nCalibration report (review before using as machine limits):")
        print(report_json)
        if args.output:
            if args.output.exists():
                raise MoonrakerError(
                    f"Refusing to overwrite existing report: {args.output}"
                )
            args.output.write_text(report_json + "\n", encoding="utf-8")
            print(f"Report saved to {args.output}")
        return 0
    except UserCancelled:
        print("Walkthrough cancelled by operator; no configuration was changed.")
        return 130
    except (MoonrakerError, ValueError, OSError) as exc:
        print(f"Aborted: {exc}", file=sys.stderr)
        print(
            "Do not retry motion until the cause is understood. "
            "Use the physical emergency stop if motion is unsafe.",
            file=sys.stderr,
        )
        return 2
    except KeyboardInterrupt:
        print(
            "\nInterrupted. If a move is still active, stop it from the UI or "
            "use the physical emergency stop.",
            file=sys.stderr,
        )
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
