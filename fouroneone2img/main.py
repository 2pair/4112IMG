import argparse

from fouroneone2img.fouroneone2img import convert, SUPPORTED_FORMATS


def main():
    parser = argparse.ArgumentParser(
        description="Convert Sony Mavica .411 image files into modern formats."
    )
    parser.add_argument(
        "input",
        help="Path to the input file."
    )
    parser.add_argument(
        "-o", "--output",
        help="Destination path/filename for the output file. If omitted, "
             "matches input name with new extension."
    )
    parser.add_argument(
        "-f", "--format",
        choices=SUPPORTED_FORMATS,
        help="Explicitly force an output format. If omitted, inferred from "
             "the output file extension."
    )

    args = parser.parse_args()
    convert(args.input, args.output, args.format)


if __name__ == "__main__":
    main()
