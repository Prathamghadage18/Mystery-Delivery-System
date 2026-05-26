import math
import sys


# This program simulates one day of FastBox deliveries.
# Usage:
#   python delivery_system.py input.json output.json
# If no file names are provided, it reads base_case.json and writes report.json.


class JsonParser:
    """Small JSON parser for this assignment, so input parsing is not delegated to json.load."""

    def __init__(self, text):
        """Store the JSON text and start reading from the first character."""
        self.text = text
        self.index = 0

    def parse(self):
        """Parse the full JSON document and make sure no extra text remains."""
        value = self.parse_value()
        self.skip_whitespace()
        if self.index != len(self.text):
            raise ValueError(f"Unexpected character at position {self.index}")
        return value

    def current(self):
        """Return the current character, or None when the parser reaches the end."""
        if self.index >= len(self.text):
            return None
        return self.text[self.index]

    def skip_whitespace(self):
        """Move past spaces, tabs, and newlines between JSON values."""
        while self.current() is not None and self.current() in " \n\r\t":
            self.index += 1

    def parse_value(self):
        """Read one JSON value: object, array, string, number, boolean, or null."""
        self.skip_whitespace()
        char = self.current()
        if char == "{":
            return self.parse_object()
        if char == "[":
            return self.parse_array()
        if char == '"':
            return self.parse_string()
        if char == "-" or (char is not None and char.isdigit()):
            return self.parse_number()
        if self.text.startswith("true", self.index):
            self.index += 4
            return True
        if self.text.startswith("false", self.index):
            self.index += 5
            return False
        if self.text.startswith("null", self.index):
            self.index += 4
            return None
        raise ValueError(f"Invalid JSON value at position {self.index}")

    def parse_object(self):
        """Parse a JSON object and return it as a Python dictionary."""
        result = {}
        self.index += 1
        self.skip_whitespace()
        if self.current() == "}":
            self.index += 1
            return result

        while True:
            self.skip_whitespace()
            if self.current() != '"':
                raise ValueError(f"Expected object key at position {self.index}")
            key = self.parse_string()
            self.skip_whitespace()
            if self.current() != ":":
                raise ValueError(f"Expected ':' after object key at position {self.index}")
            self.index += 1
            result[key] = self.parse_value()
            self.skip_whitespace()
            if self.current() == "}":
                self.index += 1
                return result
            if self.current() != ",":
                raise ValueError(f"Expected ',' in object at position {self.index}")
            self.index += 1

    def parse_array(self):
        """Parse a JSON array and return it as a Python list."""
        result = []
        self.index += 1
        self.skip_whitespace()
        if self.current() == "]":
            self.index += 1
            return result

        while True:
            result.append(self.parse_value())
            self.skip_whitespace()
            if self.current() == "]":
                self.index += 1
                return result
            if self.current() != ",":
                raise ValueError(f"Expected ',' in array at position {self.index}")
            self.index += 1

    def parse_string(self):
        """Parse a JSON string, including escaped characters such as quotes and newlines."""
        self.index += 1
        result = []
        escapes = {
            '"': '"',
            "\\": "\\",
            "/": "/",
            "b": "\b",
            "f": "\f",
            "n": "\n",
            "r": "\r",
            "t": "\t",
        }

        while True:
            if self.index >= len(self.text):
                raise ValueError("Unterminated string")
            char = self.text[self.index]
            self.index += 1
            if char == '"':
                return "".join(result)
            if char == "\\":
                escaped = self.current()
                self.index += 1
                if escaped == "u":
                    hex_digits = self.text[self.index:self.index + 4]
                    if len(hex_digits) != 4:
                        raise ValueError("Invalid unicode escape")
                    result.append(chr(int(hex_digits, 16)))
                    self.index += 4
                elif escaped in escapes:
                    result.append(escapes[escaped])
                else:
                    raise ValueError(f"Invalid escape sequence: \\{escaped}")
            else:
                result.append(char)

    def parse_number(self):
        """Parse a JSON number, supporting integers, decimals, and scientific notation."""
        start = self.index
        if self.current() == "-":
            self.index += 1
        self.consume_digits()
        if self.current() == ".":
            self.index += 1
            self.consume_digits()
        if self.current() is not None and self.current() in "eE":
            self.index += 1
            if self.current() is not None and self.current() in "+-":
                self.index += 1
            self.consume_digits()

        token = self.text[start:self.index]
        if "." in token or "e" in token or "E" in token:
            return float(token)
        return int(token)

    def consume_digits(self):
        """Move over one or more digits while parsing a number."""
        start = self.index
        while self.current() is not None and self.current().isdigit():
            self.index += 1
        if start == self.index:
            raise ValueError(f"Expected digit at position {self.index}")


def read_json_file(path):
    """Read a JSON file and parse it with the manual JsonParser above."""
    with open(path, "r", encoding="utf-8") as file:
        return JsonParser(file.read()).parse()


def to_point(value, label):
    """Convert a coordinate list like [10, 20] into a numeric (x, y) tuple."""
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{label} must be a two-item coordinate list")
    return (float(value[0]), float(value[1]))


def normalize_locations(raw_locations, section_name):
    """
    Accept both input styles used by the assignment files:
    {"W1": [0, 0]} and [{"id": "W1", "location": [0, 0]}].
    """
    if isinstance(raw_locations, dict):
        return {
            location_id: to_point(location, f"{section_name}.{location_id}")
            for location_id, location in raw_locations.items()
        }

    if isinstance(raw_locations, list):
        normalized = {}
        for item in raw_locations:
            normalized[item["id"]] = to_point(item["location"], f"{section_name}.{item['id']}")
        return normalized

    raise ValueError(f"{section_name} must be either an object or a list")


def normalize_input(data):
    """Convert the raw parsed input into consistent warehouse, agent, package, and new-agent structures."""
    warehouses = normalize_locations(data["warehouses"], "warehouses")
    agents = normalize_locations(data["agents"], "agents")
    new_agents = normalize_new_agents(data.get("new_agents", []))
    packages = []

    for package in data["packages"]:
        warehouse_id = package.get("warehouse") or package.get("warehouse_id")
        if warehouse_id not in warehouses:
            raise ValueError(f"Package {package['id']} references unknown warehouse {warehouse_id}")
        packages.append({
            "id": package["id"],
            "warehouse_id": warehouse_id,
            "destination": to_point(package["destination"], f"packages.{package['id']}.destination"),
        })

    return warehouses, agents, packages, new_agents


def normalize_new_agents(raw_new_agents):
    """
    Read optional mid-day agents.

    Supported format:
    "new_agents": [
      {"id": "A4", "location": [20, 20], "join_after_packages": 3}
    ]
    """
    if raw_new_agents is None:
        return []
    if isinstance(raw_new_agents, dict):
        converted_agents = []
        for agent_id, details in raw_new_agents.items():
            if isinstance(details, dict):
                converted_agent = dict(details)
                converted_agent["id"] = agent_id
            else:
                converted_agent = {"id": agent_id, "location": details}
            converted_agents.append(converted_agent)
        raw_new_agents = converted_agents
    if not isinstance(raw_new_agents, list):
        raise ValueError("new_agents must be a list or an object")

    new_agents = []
    for item in raw_new_agents:
        join_after = item.get("join_after_packages", item.get("join_after", 0))
        new_agents.append({
            "id": item["id"],
            "location": to_point(item["location"], f"new_agents.{item['id']}.location"),
            "join_after_packages": int(join_after),
        })

    return sorted(new_agents, key=lambda agent: (agent["join_after_packages"], agent["id"]))


def distance(point_a, point_b):
    """Calculate Euclidean distance between two (x, y) coordinates."""
    return math.sqrt((point_a[0] - point_b[0]) ** 2 + (point_a[1] - point_b[1]) ** 2)


def nearest_agent(agent_start_locations, warehouse_location):
    """
    Find the closest agent to a package warehouse.
    If distances tie, the alphabetically smaller agent id is chosen for stable output.
    """
    return min(
        agent_start_locations,
        key=lambda agent_id: (distance(agent_start_locations[agent_id], warehouse_location), agent_id),
    )


def activate_new_agents(new_agents, delivered_count, agents, agent_positions, stats):
    """Add any mid-day agents whose join point has been reached."""
    remaining_new_agents = []

    for agent in new_agents:
        if agent["join_after_packages"] <= delivered_count:
            agent_id = agent["id"]
            if agent_id in agents:
                raise ValueError(f"Agent {agent_id} already exists")

            agents[agent_id] = agent["location"]
            agent_positions[agent_id] = agent["location"]
            stats[agent_id] = {"packages_delivered": 0, "total_distance": 0.0}
        else:
            remaining_new_agents.append(agent)

    return remaining_new_agents


def simulate_deliveries(warehouses, agents, packages, new_agents=None):
    """
    Deliver every package in input order.

    Assignment is based on each active agent's original starting location, as required.
    Travel distance is based on the agent's current position, then warehouse, then destination.
    Optional new agents join once their join_after_packages value has been reached.
    """
    new_agents = list(new_agents or [])
    agents = dict(agents)
    agent_positions = dict(agents)
    stats = {
        agent_id: {"packages_delivered": 0, "total_distance": 0.0}
        for agent_id in agents
    }

    for delivered_count, package in enumerate(packages):
        new_agents = activate_new_agents(new_agents, delivered_count, agents, agent_positions, stats)
        warehouse_location = warehouses[package["warehouse_id"]]

        # Pick the nearest agent to this package's warehouse.
        agent_id = nearest_agent(agents, warehouse_location)

        # The agent travels to the warehouse first, then from warehouse to destination.
        pickup_distance = distance(agent_positions[agent_id], warehouse_location)
        delivery_distance = distance(warehouse_location, package["destination"])

        stats[agent_id]["packages_delivered"] += 1
        stats[agent_id]["total_distance"] += pickup_distance + delivery_distance
        agent_positions[agent_id] = package["destination"]

    activate_new_agents(new_agents, len(packages), agents, agent_positions, stats)
    return stats


def build_report(stats):
    """Create the final report and identify the agent with the lowest distance per package."""
    report = {}
    best_agent = None
    best_efficiency = None

    for agent_id in sorted(stats):
        delivered = stats[agent_id]["packages_delivered"]
        total_distance = round(stats[agent_id]["total_distance"], 2)
        efficiency = round(total_distance / delivered, 2) if delivered else 0.0

        # Efficiency means average distance traveled per delivered package.
        report[agent_id] = {
            "packages_delivered": delivered,
            "total_distance": total_distance,
            "efficiency": efficiency,
        }

        if delivered and (best_efficiency is None or efficiency < best_efficiency):
            best_efficiency = efficiency
            best_agent = agent_id

    report["best_agent"] = best_agent
    return report


def json_escape(text):
    """Escape text so it can be written safely inside a JSON string."""
    replacements = {
        "\\": "\\\\",
        '"': '\\"',
        "\b": "\\b",
        "\f": "\\f",
        "\n": "\\n",
        "\r": "\\r",
        "\t": "\\t",
    }
    return '"' + "".join(replacements.get(char, char) for char in text) + '"'


def to_json(value, indent=0):
    """Convert Python values back into formatted JSON text without using json.dump."""
    spaces = " " * indent
    child_indent = indent + 2
    child_spaces = " " * child_indent

    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = ["{"]
        items = list(value.items())
        for index, (key, item_value) in enumerate(items):
            comma = "," if index < len(items) - 1 else ""
            lines.append(f"{child_spaces}{json_escape(str(key))}: {to_json(item_value, child_indent)}{comma}")
        lines.append(f"{spaces}}}")
        return "\n".join(lines)
    if isinstance(value, list):
        if not value:
            return "[]"
        lines = ["["]
        for index, item in enumerate(value):
            comma = "," if index < len(value) - 1 else ""
            lines.append(f"{child_spaces}{to_json(item, child_indent)}{comma}")
        lines.append(f"{spaces}]")
        return "\n".join(lines)
    if isinstance(value, str):
        return json_escape(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def write_json_file(path, value):
    """Save the final report as JSON."""
    with open(path, "w", encoding="utf-8") as file:
        file.write(to_json(value))
        file.write("\n")


def main():
    """Run the complete delivery simulation from input file to output report."""
    # Command line arguments make it easy to test different input files.
    input_path = sys.argv[1] if len(sys.argv) > 1 else "base_case.json"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "report.json"

    data = read_json_file(input_path)
    warehouses, agents, packages, new_agents = normalize_input(data)
    stats = simulate_deliveries(warehouses, agents, packages, new_agents)
    report = build_report(stats)
    write_json_file(output_path, report)

    delivered_count = sum(agent["packages_delivered"] for agent in stats.values())
    print(f"Delivered {delivered_count} packages.")
    print(f"Report saved to {output_path}")


if __name__ == "__main__":
    main()
