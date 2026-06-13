import json

from agents.dispatcher import Dispatcher


if __name__ == "__main__":
    dispatcher = Dispatcher()
    result = dispatcher.route(["AZ-204", "AZ-400"], employee_id="EMP-001")
    print(json.dumps(result, indent=2))
