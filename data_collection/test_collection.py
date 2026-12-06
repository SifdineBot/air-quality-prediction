import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import requests

import collector
import recent_collector


class CollectionTests(unittest.TestCase):

    @patch("recent_collector.time.sleep")
    def test_timeout_then_success(self, sleep):
        download = Mock(
            side_effect=[
                requests.Timeout("Simulated timeout"),
                Path("example.csv"),
            ]
        )

        result = recent_collector.collect_with_retries(
            "Test", download, 2026
        )

        self.assertTrue(result)
        self.assertEqual(download.call_count, 2)
        sleep.assert_called_once_with(5)

    @patch("recent_collector.time.sleep")
    def test_stops_after_three_timeouts(self, sleep):
        download = Mock(
            side_effect=requests.Timeout("Simulated timeout")
        )

        result = recent_collector.collect_with_retries(
            "Test", download, 2026
        )

        self.assertFalse(result)
        self.assertEqual(download.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch("recent_collector.time.sleep")
    def test_404_is_not_retried(self, sleep):
        response = requests.Response()
        response.status_code = 404

        download = Mock(
            side_effect=requests.HTTPError(
                "Simulated 404", response=response
            )
        )

        result = recent_collector.collect_with_retries(
            "Test", download, 2026
        )

        self.assertFalse(result)
        download.assert_called_once_with(2026)
        sleep.assert_not_called()

    @patch("recent_collector.configure_logging")
    @patch(
        "recent_collector.collect_with_retries",
        side_effect=[False, True],
    )
    def test_weather_runs_even_if_pollution_fails(
        self, collect, configure_logging
    ):
        result = recent_collector.collect_recent_data()

        self.assertEqual(result, 1)
        self.assertEqual(collect.call_count, 2)

        labels = [entry.args[0] for entry in collect.call_args_list]
        self.assertEqual(labels, ["Pollution", "Weather"])

    def test_repeat_continues_after_a_failed_run(self):
        arguments = [
            "collector.py",
            "--mode", "recent",
            "--repeat-hours", "24",
        ]

        with (
            patch("sys.argv", arguments),
            patch(
                "collector.collect_recent_data",
                side_effect=[1, 0],
            ) as collect,
            patch(
                "collector.time.sleep",
                side_effect=[None, KeyboardInterrupt()],
            ) as sleep,
        ):
            with self.assertRaises(KeyboardInterrupt):
                collector.main()

        self.assertEqual(collect.call_count, 2)
        self.assertEqual(sleep.call_count, 2)
        sleep.assert_called_with(86400)

    @patch("recent_collector.configure_logging")
    @patch(
        "recent_collector.collect_with_retries",
        return_value=True,
    )
    @patch("recent_collector.datetime")
    def test_january_first_collects_previous_year(
        self, clock, collect, configure_logging
    ):
        clock.now.return_value = datetime(
            2027, 1, 1, tzinfo=timezone.utc
        )

        result = recent_collector.collect_recent_data()

        self.assertEqual(result, 0)
        years = [entry.args[2] for entry in collect.call_args_list]
        self.assertEqual(years, [2026, 2026])


if __name__ == "__main__":
    unittest.main()

    