from datetime import datetime
from typing import Any


class TimeTools:
    def get_current_date(self) -> dict[str, str]:
        now = datetime.now().astimezone()
        return {
            "date": now.date().isoformat(),
            "timezone": now.tzname() or "",
            "utc_offset": now.strftime("%z"),
        }

    def get_current_time(self) -> dict[str, str]:
        now = datetime.now().astimezone()
        return {
            "datetime": now.isoformat(timespec="seconds"),
            "timezone": now.tzname() or "",
        }

    def definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": "get_current_date",
                "description": "Get today's date, timezone and UTC offset.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "get_current_time",
                "description": "Get the current datetime with UTC offset and timezone.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            },
        ]
