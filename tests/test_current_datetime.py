from datetime import datetime, timedelta, timezone
import unittest

from backend.modules.chat.current_datetime import build_current_datetime_context


class CurrentDatetimeContextTests(unittest.TestCase):
    def test_formats_portuguese_date_weekday_time_and_timezone(self):
        brasilia = timezone(timedelta(hours=-3), name="BRT")
        current = datetime(2026, 6, 24, 17, 48, 0, tzinfo=brasilia)

        context = build_current_datetime_context(current)

        self.assertIn("quarta-feira, 24 de junho de 2026", context)
        self.assertIn("às 17:48:00", context)
        self.assertIn("Data ISO local: 2026-06-24", context)
        self.assertIn("BRT (UTC-03:00)", context)

    def test_does_not_force_unsolicited_datetime_announcement(self):
        context = build_current_datetime_context(
            datetime(2026, 6, 24, 17, 48, 0, tzinfo=timezone.utc)
        )

        self.assertIn("não anuncie a data ou a hora sem necessidade", context)


if __name__ == "__main__":
    unittest.main()
