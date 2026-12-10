#!/usr/bin/env python3
"""LynkDoc - a lightweight static documentation site builder.

Usage:
    python main.py                      build ./docs into ./dist
    python main.py --src docs --out dist
    python main.py --config site.json

The generated site is a plain folder of HTML, CSS and JS files, ready for
GitHub Pages, a CDN or any static file server.
"""

import argparse
import os
import sys

from lynkdoc import __author__, __url__, __version__

BANNER = """----------
LynkDoc version {version}
Copyright (c) 2026 {author}
{url}
----------"""


def _supports_color():
    if os.environ.get("NO_COLOR"):
        return False
    if not hasattr(sys.stdout, "isatty") or not sys.stdout.isatty():
        return False
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
            return True
        except Exception:
            return False
    return True


class Printer(object):
    COLORS = {
        "dim": "\033[2m",
        "bold": "\033[1m",
        "green": "\033[32m",
        "cyan": "\033[36m",
        "yellow": "\033[33m",
        "red": "\033[31m",
    }

    def __init__(self):
        self.color = _supports_color()

    def __call__(self, text="", color=None):
        if color and self.color:
            sys.stdout.write("%s%s\033[0m\n" % (self.COLORS.get(color, ""), text))
        else:
            sys.stdout.write(text + "\n")
        sys.stdout.flush()


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="lynkdoc",
        description="Build a static documentation site from Markdown.",
    )
    parser.add_argument("src", nargs="?", help="source directory (default: docs)")
    parser.add_argument("-o", "--out", help="output directory (default: dist)")
    parser.add_argument("-c", "--config", default="config.json", help="config file path")
    parser.add_argument(
        "--serve", action="store_true", help="serve the output folder after building"
    )
    parser.add_argument("--port", type=int, default=8080, help="port for --serve")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="delete the output folder before building instead of patching it",
    )
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    return parser.parse_args(argv)


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    args = parse_args(argv if argv is not None else sys.argv[1:])

    if args.version:
        print(__version__)
        return 0

    print(BANNER.format(version=__version__, author=__author__, url=__url__))

    config_path = args.config
    root = os.getcwd()
    if config_path and os.path.isfile(config_path):
        root = os.path.dirname(os.path.abspath(config_path)) or root

    try:
        from lynkdoc.config import load_config
        from lynkdoc.site import Site
    except ImportError as error:
        print("Failed to import the builder: %s" % error)
        return 1

    try:
        import markdown  # noqa: F401
    except ImportError:
        print(
            "Missing dependency: Markdown.\n"
            "Install it with:  pip install -r requirements.txt"
        )
        return 1

    cfg = load_config(config_path if os.path.isfile(config_path) else None)
    if args.src:
        cfg["srcDir"] = args.src
    if args.out:
        cfg["outDir"] = args.out

    say = Printer()
    say("  %-10s %s" % ("source", os.path.normpath(os.path.join(root, cfg["srcDir"]))), "dim")
    say("  %-10s %s" % ("output", os.path.normpath(os.path.join(root, cfg["outDir"]))), "dim")
    say("")

    try:
        site = Site(cfg, root).load()
    except SystemExit as error:
        say(str(error), "red")
        return 1

    for locale in site.locales:
        if not os.path.isdir(locale.root):
            say("  ! missing locale directory: %s" % locale.root, "yellow")

    total = len(site.pages)
    if total == 0:
        say("No Markdown files found in %s" % site.src, "red")
        return 1

    if not args.clean:
        say("  incremental build - append --clean for a full rebuild", "dim")
    say("  building %d page(s) in %d locale(s) ..." % (total, len(site.locales)))
    try:
        elapsed = site.build(clean=args.clean)
    except Exception as error:  # pragma: no cover - friendly failure
        say("")
        say("Build failed: %s" % error, "red")
        if os.environ.get("LYNKDOC_DEBUG"):
            raise
        return 1

    say("")
    say("  done in %.2fs  ->  %s" % (elapsed, cfg["outDir"]), "green")
    say("  %d page(s), generated at %s" % (total, site.out), "dim")

    if args.serve:
        return serve(site.out, args.port)
    return 0


def serve(directory, port):
    """Optional preview server; the build itself never needs a server."""
    import functools
    import http.server
    import socketserver

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=directory)

    class Server(socketserver.TCPServer):
        allow_reuse_address = True

    try:
        with Server(("127.0.0.1", port), handler) as httpd:
            print("")
            print("  Serving %s at http://127.0.0.1:%d/ (Ctrl+C to stop)" % (directory, port))
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  stopped")
    except OSError as error:
        print("Could not start the preview server: %s" % error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
