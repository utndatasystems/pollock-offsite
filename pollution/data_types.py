import datetime
import sys
import warnings
from dateutil.parser._parser import UnknownTimezoneWarning
from price_parser import Price

warnings.simplefilter(action='ignore', category=UnknownTimezoneWarning)

# CPython caps int(str) at 4300 digits by default (raises ValueError above it).
# parse_cell swallows that ValueError, so extremely long integer fields (e.g. the
# 10k-digit extremelyLongFields pollution) would silently fall through to float()
# and normalize to 'inf'. Raise the cap so long integers stay classified/compared
# as integers instead of collapsing to 'inf'.
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(1_000_000)

import dateutil.parser

class CellType():
    EMPTY = "TYPE_EMPTY"  # 0
    BOOLEAN = "TYPE_BOOLEAN"  # 1
    INTEGER = "TYPE_INT"  # 2
    FLOAT = "TYPE_FLOAT"  # 3
    TIME = "TYPE_TIME"  # 4
    DATE = "TYPE_DATE"  # 5
    STRING = "TYPE_STRING"  # 6
    CURRENCY = "TYPE_PRICE" #7


class customDateParserInfo(dateutil.parser.parserinfo):
    JUMP = [' ', '.', ',', ';', '-', '/', "'"]


# Clock times: hours, optionally minutes and seconds, separated by ":" or a
# single space, optionally followed by "h" or " h". Formats are tried in order.
_TIME_FORMATS = (
    "%H", "%H%M", "%H%M%S",
    "%H:%M", "%H:%M:%S",
    "%H %M", "%H %M %S",
    "%Hh", "%H h", "%H%Mh", "%H%M h",
    "%H:%Mh", "%H:%M h", "%H:%M:%Sh", "%H:%M:%S h",
)


def parse_time(val):
    """Parse a clock time to a datetime.time; raise ValueError otherwise."""
    # strptime would also accept runs of whitespace and an upper-case "H".
    if not val or "  " in val or any(not (c.isdecimal() or c in ": h") for c in val):
        raise ValueError(f"couldn't parse {val!r} as time")
    for fmt in _TIME_FORMATS:
        try:
            return datetime.datetime.strptime(val, fmt).time()
        except ValueError:
            pass
    raise ValueError(f"couldn't parse {val!r} as time")


def parse_cell(val, strip_comma=False):
    """ If stripping comma, strips comma to recognize integers, otherwise transforms them into full stops for floating points.
    """

    if not val.split() or val.isspace():
        return CellType.EMPTY
    try:
        if val in ["True", "true", "False", "false"] or int(val) == 0 or int(val) == 1:
            return CellType.BOOLEAN
    except ValueError:
        pass

    val.replace(',', '') if strip_comma else val.replace(',', '.')

    try:
        int(val)
        return CellType.INTEGER
    except ValueError:
        pass
    try:
        float(val)
        return CellType.FLOAT
    except ValueError:
        pass
    try:
        parse_time(val)
        return CellType.TIME
    except ValueError:
        pass
    try:
        dateutil.parser.parse(val, parserinfo=customDateParserInfo())
        return CellType.DATE
    except (ValueError, OverflowError, TypeError) as e:
        pass
    price = Price.fromstring(val)
    if (price.currency is not None) and (price.amount is not None):
        return CellType.CURRENCY
    else:
        return CellType.STRING


def normalize_cell(cell):
    if cell is None or cell == "":
        return ""
    if type(cell) == type("string"):
        val = cell
    else:
        val = "".join([v.text or "" for v in cell if v.tag == "value"])

    typ = parse_cell(val, False)

    if typ == CellType.BOOLEAN:
        if val in ["False", "false", "0", 0, 0.]:
            return "0"
        elif val in ["True", "true", "1", 1, 1.]:
            return "1"
        else:
            return(str(bool(int(val))))

    elif typ == CellType.INTEGER:
        if val in ["NULL", "", "N/A"]:
            return "0"
        else:
            return str(int(val))
    elif typ == CellType.FLOAT:
        return str(float(val))
    elif typ == CellType.DATE:
        return str(dateutil.parser.parse(val, parserinfo=customDateParserInfo()))
    elif typ == CellType.TIME:
        return str(parse_time(val))
    elif typ == CellType.CURRENCY:
        price = Price.fromstring(val)
        return price.currency+str(price.amount_float)
    else:
        return val.lower()
