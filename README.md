# parsedatetime
Parse human-readable date/time strings.

[![PyPI Version][pypi-image]][pypi-url]
[![Build Status][build-image]][build-url]

Parsedatetime now targets Python 3 and is currently tested with Python 3.10 through 3.15

Use https://github.com/bear/parsedatetime/releases/tag/v2.6 if you need Python 2.7 compatibility.

## Installing
You can install parsedatetime using
```
pip install parsedatetime
```

## Development environment
Development uses [uv](https://docs.astral.sh/uv/); dev dependencies are locked in `uv.lock`
```
just env
```

## Running Tests
From the source directory
```
just test
```

PyICU is optional. Some locale tests use it when it is installed (`pip install PyICU`, which needs `icu4c`; on macOS: `brew install icu4c`) and otherwise fall back to the built-in locale data.

# Using parsedatetime
Detailed examples can be found in the [examples](https://github.com/bear/parsedatetime/tree/main/examples) directory of the source repository.

as a time `tuple`
```python
import parsedatetime
    
cal = parsedatetime.Calendar()
cal.parse("tomorrow")
```

as a Python `datetime` object
```python
from datetime import datetime

time_struct, parse_status = cal.parse("tomorrow")
datetime(*time_struct[:6])
```

with timezone support using `pytz`
```python
import parsedatetime
from pytz import timezone

cal = parsedatetime.Calendar()
datetime_obj, _ = cal.parseDT(datetimeString="tomorrow", tzinfo=timezone("US/Pacific"))
```

with day-first dates

Numeric dates such as `03/04/2026` are read month first (March 4) by default. To read them day first (April 3), use a built-in day-first locale such as `en_AU`:
```python
cal = parsedatetime.Calendar(parsedatetime.Constants("en_AU"))
cal.parse("03/04/2026")
```

or keep the default locale and set the order yourself:
```python
cal = parsedatetime.Calendar()
cal.ptc.dp_order = ["d", "m", "y"]
cal.parse("03/04/2026")
```

## Documentation
The generated documentation is included by default in the `docs` directory and can also be viewed online at https://bear.im/code/parsedatetime/docs/index.html

## Notes
The `Calendar` class has a member property named `ptc` which is created during the class init method to be an instance of `parsedatetime_consts.CalendarConstants()`.

## History
The code in `parsedatetime` has been implemented over the years in many different languages (C, Clipper, Delphi) as part of different custom/proprietary systems I've worked on.  Sadly the previous code is not "open" in any sense of that word.

When I went to work for Open Source Applications Foundation and realized that the Chandler project could benefit from my experience with parsing of date/time text I decided to start from scratch and implement the code using Python and make it truly open.

After working on the initial concept and creating something that could be shown to the Chandler folks, the code has now evolved to its current state with the help of the Chandler folks, most especially Darshana.

<!-- Badges -->
[pypi-image]: https://img.shields.io/pypi/v/parsedatetime
[pypi-url]: https://pypi.org/project/parsedatetime/
[build-image]: https://circleci.com/gh/bear/parsedatetime.svg?style=svg
[build-url]: https://circleci.com/gh/bear/parsedatetime
