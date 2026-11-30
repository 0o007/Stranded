#!/usr/bin/env python3
"""Demo for package-level main.

Ex.

```bash
python3 -m demo -help
```

"""

import sys

from .cli import help_flag, log_level_flag, main, run

print(run(help_flag | log_level_flag | main, *sys.argv[1:]))
