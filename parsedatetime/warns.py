# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
parsedatetime/warns.py

All subclasses inherited from `Warning` class

"""

import warnings


class pdtDeprecationWarning(DeprecationWarning):
    pass


class pdtPendingDeprecationWarning(PendingDeprecationWarning):
    pass


class pdt20DeprecationWarning(pdtPendingDeprecationWarning):
    pass


warnings.simplefilter("default", pdtDeprecationWarning)
warnings.simplefilter("ignore", pdtPendingDeprecationWarning)
