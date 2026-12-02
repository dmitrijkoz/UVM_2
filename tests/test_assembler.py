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
        program = assemble_text(
            "load_const 1\nload\nstore 2\nbitreverse 3"
        )
        self.assertEqual(
            [item.spec.mnemonic for item in program],
            ["LOAD_CONST", "LOAD", "STORE", "BITREVERSE"],
        )
    def test_rejects_unknown_instruction(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "неизвестная команда"):
            assemble_text("UNKNOWN 1")
    def test_rejects_missing_or_extra_operands(self) -> None:
        invalid_programs = [
            "LOAD_CONST",
            "LOAD 5",
            "STORE",
            "BITREVERSE 1 2",
        ]
        for source in invalid_programs:
            with self.subTest(source=source):
                with self.assertRaises(AssemblyError):
                    assemble_text(source)
    def test_rejects_non_integer_operand(self) -> None:
        message = "не является целым числом"
        with self.assertRaisesRegex(AssemblyError, message):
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
        expected = bytes(
            (
                0xBF,
                0x11,
                0x00,
                0x05,
                0x2B,
                0x18,
                0x00,
                0x16,
                0x04,
                0x00,
            )
        )
        self.assertEqual(encode_program(instructions), expected)
class CommandLineTests(unittest.TestCase):
    def test_cli_writes_binary_and_test_output(self) -> None:
        root = Path(__file__).resolve().parents[1]
        source = root / "examples" / "variant10_tests.asm"
        expected_binary = bytes(
            (
                0xBF,
                0x11,
                0x00,
                0x05,
                0x2B,
                0x18,
                0x00,
                0x16,
                0x04,
                0x00,
            )
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory) / "build" / "program.bin"
            ir_output = (
                Path(temporary_directory) / "build" / "program.ir.json"
            )
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.main",
                    str(source),
                    "--output",
                    str(output),
                    "--ir-output",
                    str(ir_output),
                    "--test",
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Ассемблировано команд: 4", result.stdout)
            self.assertIn("Размер двоичного файла: 10 байт", result.stdout)
            self.assertIn("0xBF, 0x11, 0x00", result.stdout)
            self.assertIn("0x05", result.stdout)
            self.assertEqual(output.read_bytes(), expected_binary)
            saved_ir = json.loads(ir_output.read_text(encoding="utf-8"))
            self.assertEqual(saved_ir["instruction_count"], 4)
if __name__ == "__main__":
    unittest.main()