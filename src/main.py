import argparse
import sys
from pathlib import Path

from .assembler import (
    AssemblyError,
    assemble_file,
    build_ir,
    encode_program,
    format_ir,
    format_machine_code,
    write_binary,
    write_ir,
)
def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="variant10-assembler",
        description=(
            "Ассемблер УВМ, вариант 10. Преобразует команды "
            "в машинный код."
        ),
    )
    parser.add_argument("input", type=Path, help="путь к исходному .asm-файлу")
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="путь для сохранения двоичного файла (.bin)",
    )
    parser.add_argument(
        "--ir-output",
        type=Path,
        help="необязательный путь для сохранения промежуточного JSON",
    )
    parser.add_argument(
        "-t",
        "--test",
        "--testing",
        action="store_true",
        help="вывести промежуточное представление и машинные байты",
    )
    return parser
def main(argv: list[str] | None = None) -> int:
    args = create_parser().parse_args(argv)
    try:
        instructions = assemble_file(args.input)
        machine_code = encode_program(instructions)
        write_binary(machine_code, args.output)
        if args.ir_output is not None:
            write_ir(build_ir(instructions), args.ir_output)
    except AssemblyError as exc:
        print(f"Ошибка ассемблирования: {exc}", file=sys.stderr)
        return 1
    print(f"Ассемблировано команд: {len(instructions)}")
    print(f"Размер двоичного файла: {len(machine_code)} байт")
    print(f"Двоичный файл сохранён: {args.output}")
    if args.ir_output is not None:
        print(f"Промежуточное представление сохранено: {args.ir_output}")
    if args.test:
        print()
        print(format_ir(instructions))
        print()
        print(format_machine_code(instructions))
    return 0
if __name__ == "__main__":
    raise SystemExit(main())