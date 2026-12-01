# /// script
# requires-python = ">=3.10"
# dependencies = ["python-escpos==3.1"]
# ///
"""Print one Poke Otter order insert on a macOS receipt-printer queue."""

import argparse
from datetime import date
import subprocess
import textwrap


# Keep the cap, ball emblem, whiskers and little trading card from the mascot.
MASCOT = r"""
          .-====-.
       .-'  (@)   '-.
     (o)___=====____(o)
       /  o     o  \
      =\    (Y)    /=
       '-.  \_/ .-'
    .---. /'---'\   .-.
    | * |(       ) (-@-)
    '---' '-----'   '-'
""".strip("\n")


def field(value):
    value = value.strip()
    if not value or not value.isprintable():
        raise argparse.ArgumentTypeError("expected non-empty, single-line text")
    # Avoid silently substituting a '?' in a customer or card name.
    try:
        value.encode("cp858")
    except UnicodeEncodeError:
        raise argparse.ArgumentTypeError("use a spelling printable in Western European CP858")
    return value


def order_date(value):
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return day
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected a calendar date in YYYY-MM-DD format")


def render(customer, day, cards, width):
    logo = textwrap.dedent(MASCOT).splitlines()
    pad = " " * ((width - max(map(len, logo))) // 2)
    lines = [pad + row for row in logo]
    lines.extend(["Poke Otter".center(width).rstrip(), ""])
    lines.extend(textwrap.wrap(f"Thank you for your order, {customer}!", width))
    lines.extend([f"Order date: {day:%d %b %Y}", "", "Cards packed:"])
    for card in cards:
        lines.extend(textwrap.wrap(card, width, initial_indent="- ", subsequent_indent="  "))
    return "\n".join(lines) + "\n"


def print_slip(text, queue):
    from escpos.printer import Dummy

    printer = Dummy()
    printer.hw("INIT")
    printer.charcode("CP858")
    printer.text(text + "\n\n")
    printer.cut(feed=False)
    result = subprocess.run(
        ["lp", "-d", queue, "-o", "raw", "-t", "Poke Otter order slip"],
        input=printer.output, stdout=subprocess.PIPE, check=True,
    )
    print(result.stdout.decode().strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", type=field, required=True)
    parser.add_argument("--date", type=order_date, required=True, metavar="YYYY-MM-DD")
    parser.add_argument("--card", action="append", type=field, required=True, help="repeat per card")
    parser.add_argument("--queue", default="Printer_POS_80")
    parser.add_argument("--width", type=int, choices=(40, 48), default=48)
    parser.add_argument("--preview", action="store_true", help="display the slip without printing")
    args = parser.parse_args()
    text = render(args.customer, args.date, args.card, args.width)
    if args.preview:
        print(text, end="")
    else:
        try:
            print_slip(text, args.queue)
        except (OSError, subprocess.CalledProcessError) as exc:
            parser.exit(1, f"Could not submit slip to {args.queue}: {exc}\n")


if __name__ == "__main__":
    main()
