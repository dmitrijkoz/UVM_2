import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.assembler import (
    AssemblyError,
    assemble_text,
    encode_instruction,
    encode_program,
)
def expected_machine_code() -> bytes:
    return bytes.fromhex("BF 11 00 05 2B 18 00 16 04 00")
def run_cli(
    root: Path, binary_path: Path, ir_path: Path
) -> subprocess.CompletedProcess:
    source_path = root / "examples" / "variant10_tests.asm"
    command = [
        sys.executable,
        "-m",
        "src.main",
        str(source_path),
        "--output",
        str(binary_path),
        "--ir-output",
        str(ir_path),
        "--test",
    ]
    return subprocess.run(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
class ParserTests(unittest.TestCase):
    def test_accepts_decimal_hex_and_comments(self) -> None:
        program = assemble_text(
            "# example\nLOAD_CONST 0x237 ; decimal value 567\n"
            "LOAD\nSTORE, 0x305\nBITREVERSE 130\n"
        )
        self.assertEqual(len(program), 4)
        self.assertEqual(program[0].operand, 567)
        self.assertEqual(program[2].operand, 773)
    def test_mnemonics_are_case_insensitive(self) -> None:
        program = assemble_text("load_const 1\nload\nstore 2\nbitreverse 3")
        self.assertEqual(
            [item.spec.mnemonic for item in program],
            ["LOAD_CONST", "LOAD", "STORE", "BITREVERSE"],
        )
    def test_rejects_unknown_instruction(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "неизвестная команда"):
            assemble_text("UNKNOWN 1")
    def test_rejects_missing_or_extra_operands(self) -> None:
        invalid_programs = ["LOAD_CONST", "LOAD 5", "STORE", "BITREVERSE 1 2"]
        for source in invalid_programs:
            with self.subTest(source=source):
                with self.assertRaises(AssemblyError):
                    assemble_text(source)
    def test_rejects_non_integer_operand(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "не является целым числом"):
            assemble_text("STORE abc")
    def test_rejects_operand_outside_20_bit_range(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "0..1048575"):
            assemble_text("LOAD_CONST 1048576")
    def test_rejects_operand_outside_15_bit_range(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "0..32767"):
            assemble_text("STORE 32768")
    def test_rejects_negative_operand(self) -> None:
        with self.assertRaises(AssemblyError):
            assemble_text("BITREVERSE -1")
    def test_rejects_empty_program(self) -> None:
        message = "не содержит ни одной команды"
        with self.assertRaisesRegex(AssemblyError, message):
            assemble_text("# only a comment\n; still only a comment\n")
class EncoderTests(unittest.TestCase):
    def test_instruction_bytes_match_the_specification(self) -> None:
        instructions = assemble_text(
            "LOAD_CONST 567\nLOAD\nSTORE 773\nBITREVERSE 130"
        )
        expected = [
            bytes((0xBF, 0x11, 0x00)),
            bytes((0x05,)),
            bytes((0x2B, 0x18, 0x00)),
            bytes((0x16, 0x04, 0x00)),
        ]
        actual = [encode_instruction(item) for item in instructions]
        self.assertEqual(actual, expected)
    def test_program_is_concatenation_of_instruction_bytes(self) -> None:
        instructions = assemble_text(
            "LOAD_CONST 567\nLOAD\nSTORE 773\nBITREVERSE 130"
        )
        self.assertEqual(encode_program(instructions), expected_machine_code())
class CommandLineTests(unittest.TestCase):
    def run_in_temporary_directory(self, directory: str):
        root = Path(__file__).resolve().parents[1]
        output = Path(directory) / "build" / "program.bin"
        ir_output = Path(directory) / "build" / "program.ir.json"
        result = run_cli(root, output, ir_output)
        return result, output, ir_output
    def test_cli_writes_binary_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result, output, _ = self.run_in_temporary_directory(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_bytes(), expected_machine_code())
    def test_cli_prints_summary_and_test_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result, _, _ = self.run_in_temporary_directory(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Ассемблировано команд: 4", result.stdout)
            self.assertIn("Размер двоичного файла: 10 байт", result.stdout)
            self.assertIn("0xBF, 0x11, 0x00", result.stdout)
            self.assertIn("0x05", result.stdout)
    def test_cli_writes_intermediate_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result, _, ir_output = self.run_in_temporary_directory(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            saved_ir = json.loads(ir_output.read_text(encoding="utf-8"))
            self.assertEqual(saved_ir["instruction_count"], 4)
if __name__ == "__main__":
    unittest.main()