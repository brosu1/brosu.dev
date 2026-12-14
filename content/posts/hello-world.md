+++
title = "Hello World"
date = 2026-12-13
tags = ["meta", "hugo"]
description = "Sample post exercising markdown and code highlighting."
+++

Body text follows the nojs look: justified paragraphs, plain links like [Hugo](https://gohugo.io),
`inline code`, and *emphasis*.

## Code

```python
import socket

def banner(host: str, port: int = 22) -> bytes:
    """Grab a service banner."""
    with socket.create_connection((host, port), timeout=3) as s:
        return s.recv(1024)  # first packet only

print(banner("127.0.0.1"))
```

```c
#include <stdio.h>

int main(int argc, char **argv) {
    char buf[64];
    for (int i = 0; i < argc; i++)
        snprintf(buf, sizeof buf, "%s\n", argv[i]);
    return 0;
}
```

```nix
colorschemes.onedark = {
  enable = true;
  settings.style = "darker";
};
```

```bash
nix develop -c hugo server -D
```

## Other blocks

> A blockquote.

| Column | Value |
|--------|-------|
| a      | 1     |
| b      | 2     |

- one
- two
