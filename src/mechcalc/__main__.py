"""Run the calculation kernel as a line-oriented JSON process: ``python -m mechcalc``."""

import sys

from .runner import main

sys.exit(main())
