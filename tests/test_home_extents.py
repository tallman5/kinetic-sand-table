import unittest

from software.kinetic_sand_table.home_extents import (
    HomeExtentsWizard,
    MoonrakerError,
    build_absolute_xy_move,
    build_set_sgthrs,
    candidate_sgthrs_from_successes,
    coordinate_component,
    next_inward_target,
    parse_endstop_states,
    validate_sgthrs_trial,
)


class CoordinateParsingTests(unittest.TestCase):
    def test_reads_klipper_coordinate_arrays(self):
        self.assertEqual(coordinate_component([12.5, 23.0, 0.0, 0.0], "x"), 12.5)
        self.assertEqual(coordinate_component([12.5, 23.0, 0.0, 0.0], "y"), 23.0)

    def test_reads_mapping_coordinates(self):
        self.assertEqual(coordinate_component({"x": 12, "y": 23}, "y"), 23.0)

    def test_rejects_missing_coordinates(self):
        with self.assertRaises(MoonrakerError):
            coordinate_component([1.0], "y")


class EndstopStateTests(unittest.TestCase):
    def test_parses_open_and_triggered_values(self):
        self.assertEqual(
            parse_endstop_states(
                {"stepper_x": False, "stepper_y": "open", "stepper_z": True}
            ),
            {"stepper_x": False, "stepper_y": False},
        )

    def test_parses_triggered_values(self):
        self.assertEqual(
            parse_endstop_states(
                {"stepper_x": "TRIGGERED", "stepper_y": True}
            ),
            {"stepper_x": True, "stepper_y": True},
        )

    def test_parses_numeric_open_and_triggered_values(self):
        self.assertEqual(
            parse_endstop_states({"stepper_x": 0, "stepper_y": 1}),
            {"stepper_x": False, "stepper_y": True},
        )

    def test_rejects_unrecognized_numeric_state(self):
        with self.assertRaises(MoonrakerError):
            parse_endstop_states({"stepper_x": 2, "stepper_y": 0})

    def test_requires_both_xy_endstops(self):
        with self.assertRaises(MoonrakerError):
            parse_endstop_states({"stepper_x": False})


class SgthrsTuningTests(unittest.TestCase):
    def test_builds_axis_specific_runtime_setting(self):
        self.assertEqual(
            build_set_sgthrs("x", 66),
            "SET_TMC_FIELD STEPPER=stepper_x FIELD=SGTHRS VALUE=66",
        )

    def test_rejects_invalid_axis_or_value(self):
        for axis, value in (("z", 10), ("x", -1), ("y", 256), ("x", 1.5)):
            with self.subTest(axis=axis, value=value):
                with self.assertRaises(ValueError):
                    build_set_sgthrs(axis, value)

    def test_candidate_uses_one_third_of_observed_good_range(self):
        self.assertEqual(candidate_sgthrs_from_successes([30, 60, 90]), 50)
        self.assertIsNone(candidate_sgthrs_from_successes([66, 66]))

    def test_trial_values_start_at_255_and_decrease_in_bounded_steps(self):
        validate_sgthrs_trial(255, None)
        validate_sgthrs_trial(245, 255)
        validate_sgthrs_trial(245, 245)

    def test_rejects_trial_values_outside_tuning_sequence(self):
        for value, previous in ((66, None), (244, 255), (256, 255), (246, 245)):
            with self.subTest(value=value, previous=previous):
                with self.assertRaises(ValueError):
                    validate_sgthrs_trial(value, previous)


class BoundedMotionTests(unittest.TestCase):
    def test_step_is_clamped_to_software_margin(self):
        self.assertEqual(next_inward_target(10.0, 0.0, 10.0, 5.0), 5.0)

    def test_does_not_move_at_or_inside_guard(self):
        self.assertIsNone(next_inward_target(5.0, 0.0, 10.0, 5.0))
        self.assertIsNone(next_inward_target(4.0, 0.0, 10.0, 5.0))

    def test_absolute_xy_move_never_mentions_z(self):
        command = build_absolute_xy_move(12.0, 34.0, 300.0)
        self.assertEqual(
            command,
            "SAVE_GCODE_STATE NAME=HOME_EXTENTS\n"
            "G90\nG1 X12 Y34 F300\nM400\n"
            "RESTORE_GCODE_STATE NAME=HOME_EXTENTS MOVE=0",
        )
        self.assertNotIn("Z", command)

    def test_refuses_xy_move_until_both_axes_are_homed(self):
        class FakeClient:
            def run_gcode(self, _script):
                self.called = True

            called = False

        client = FakeClient()
        wizard = HomeExtentsWizard(
            client,
            step_mm=10.0,
            feed_mm_min=300.0,
            margin_mm=5.0,
            input_fn=lambda _prompt: "",
            output_fn=lambda _message: None,
        )
        current = {
            "axis_minimum": [0.0, 0.0, 0.0, 0.0],
            "axis_maximum": [350.0, 350.0, 0.0, 0.0],
            "homed_axes": "x",
            "position": [10.0, 10.0, 0.0, 0.0],
        }

        with self.assertRaises(MoonrakerError):
            wizard._move_to(10.0, 10.0, "test", current)
        self.assertFalse(client.called)


if __name__ == "__main__":
    unittest.main()
