from __future__ import annotations
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from .instructions import INSTRUCTIONS, InstructionSpec
class AssemblyError(ValueError):
    pass
@dataclass(frozen=True)
class ParsedInstruction:
    spec: InstructionSpec
    operand: int | None
    source_line: int
    def to_ir(self) -> dict[str, Any]:
        fields: dict[str, dict[str, Any]] = {
            "A": {"value": self.spec.code_a, "bits": "0-2"}
        }
        if self.spec.operand_bits is not None:
            assert self.operand is not None
            fields["B"] = {
                "value": self.operand,
                "bits": f"3-{self.spec.operand_bits + 2}",
            }
        return {
            "source_line": self.source_line,
            "mnemonic": self.spec.mnemonic,
            "size_bytes": self.spec.size_bytes,
            "fields": fields,
            "description": self.spec.description,
        }
def parse_integer(token: str, line_number: int) -> int:
    try:
        return int(token, 0)
    except ValueError as exc:
        raise AssemblyError(
            f"Строка {line_number}: '{token}' не является целым числом. "
            "Допустимы десятичная и шестнадцатеричная записи (0x...)."
        ) from exc
def parse_instruction(line: str, line_number: int) -> ParsedInstruction:
    source = re.split(r"[#;]", line, maxsplit=1)[0].strip()
    if not source:
        raise AssemblyError(f"Строка {line_number}: пустая команда.")
    tokens = [part for part in re.split(r"[\s,]+", source) if part]
    mnemonic = tokens[0].upper()
    spec = INSTRUCTIONS.get(mnemonic)
    if spec is None:
        known = ", ".join(INSTRUCTIONS)
        raise AssemblyError(
            f"Строка {line_number}: неизвестная команда '{tokens[0]}'. "
            f"Поддерживаются: {known}."
        )
    expected_count = 1 if spec.operand_bits is None else 2
    if len(tokens) != expected_count:
        if spec.operand_bits is None:
            requirement = "команда не принимает операнд"
        else:
            requirement = "требуется ровно один операнд"
        raise AssemblyError(
            f"Строка {line_number}: неверное число аргументов для "
            f"{spec.mnemonic}: {requirement}."
        )
    operand: int | None = None
    if spec.operand_bits is not None:
        operand = parse_integer(tokens[1], line_number)
        assert spec.operand_max is not None
        if not 0 <= operand <= spec.operand_max:
            raise AssemblyError(
                f"Строка {line_number}: операнд команды {spec.mnemonic} "
                f"должен находиться в диапазоне 0..{spec.operand_max} "
                f"(поле B занимает {spec.operand_bits} бит)."
            )
    return ParsedInstruction(spec, operand, line_number)
def assemble_text(source: str) -> list[ParsedInstruction]:
    instructions: list[ParsedInstruction] = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        content = re.split(r"[#;]", line, maxsplit=1)[0].strip()
        if content:
            instructions.append(parse_instruction(line, line_number))
    if not instructions:
        raise AssemblyError("Исходный файл не содержит ни одной команды.")
    return instructions
def assemble_file(source_path: Path) -> list[ParsedInstruction]:
    try:
        source = source_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AssemblyError(
            f"Не удалось прочитать исходный файл '{source_path}': {exc}"
        ) from exc
    return assemble_text(source)
def build_ir(instructions: list[ParsedInstruction]) -> dict[str, Any]:
    return {
        "variant": 10,
        "stage": 1,
        "representation": "intermediate",
        "instruction_count": len(instructions),
        "instructions": [instruction.to_ir() for instruction in instructions],
    }
def write_ir(ir: dict[str, Any], output_path: Path) -> None:
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(ir, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise AssemblyError(
            f"Не удалось записать промежуточное представление "
            f"в '{output_path}': {exc}"
        ) from exc
def encode_instruction(instruction: ParsedInstruction) -> bytes:
    encoded_value = instruction.spec.code_a
    if instruction.spec.operand_bits is not None:
        if instruction.operand is None:
            raise AssemblyError(
                f"Для команды {instruction.spec.mnemonic} отсутствует поле B."
            )
        encoded_value |= instruction.operand << 3
    try:
        return encoded_value.to_bytes(
            instruction.spec.size_bytes,
            byteorder="little",
            signed=False,
        )
    except OverflowError as exc:
        raise AssemblyError(
            f"Не удалось закодировать команду {instruction.spec.mnemonic}."
        ) from exc
def encode_program(instructions: list[ParsedInstruction]) -> bytes:
    return b"".join(encode_instruction(item) for item in instructions)
def write_binary(machine_code: bytes, output_path: Path) -> None:
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(machine_code)
    except OSError as exc:
        raise AssemblyError(
            f"Не удалось записать двоичный файл '{output_path}': {exc}"
        ) from exc
def format_ir(instructions: list[ParsedInstruction]) -> str:
    lines = [
        "ПРОМЕЖУТОЧНОЕ ПРЕДСТАВЛЕНИЕ — ВАРИАНТ 10",
        "=" * 48,
    ]
    for index, instruction in enumerate(instructions, start=1):
        lines.append(
            f"[{index}] {instruction.spec.mnemonic} "
            f"(размер: {instruction.spec.size_bytes} байт)"
        )
        lines.append(f"    A = {instruction.spec.code_a} (биты 0–2)")
        if instruction.spec.operand_bits is not None:
            assert instruction.operand is not None
            last_bit = instruction.spec.operand_bits + 2
            lines.append(
                f"    B = {instruction.operand} (биты 3–{last_bit})"
            )
        else:
            lines.append("    Поле B отсутствует")
    return "\n".join(lines)
def format_machine_code(instructions: list[ParsedInstruction]) -> str:
    """Format encoded instructions as hexadecimal byte sequences."""

    lines = ["МАШИННЫЙ КОД — ВАРИАНТ 10", "=" * 32]
    for index, instruction in enumerate(instructions, start=1):
        byte_values = encode_instruction(instruction)
        formatted_bytes = ", ".join(
            f"0x{value:02X}" for value in byte_values
        )
        lines.append(
            f"[{index}] {instruction.spec.mnemonic}: {formatted_bytes}"
        )
    return "\n".join(lines)