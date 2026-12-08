import unittest
from pathlib import Path

from src.assembler import assemble_file, build_ir, encode_program
ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BYTES = bytes(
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
class Variant10SpecificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.instructions = assemble_file(
            ROOT / "examples" / "variant10_tests.asm"
        )
        self.ir = build_ir(self.instructions)
    def test_intermediate_representation(self) -> None:
        self.assertEqual(self.ir["variant"], 10)
        self.assertEqual(self.ir["instruction_count"], 4)
        self.assertEqual(
            [item["mnemonic"] for item in self.ir["instructions"]],
            ["LOAD_CONST", "LOAD", "STORE", "BITREVERSE"],
        )
        self.assertEqual(
            [item["fields"]["A"]["value"] for item in self.ir["instructions"]],
            [7, 5, 3, 6],
        )
        self.assertEqual(
            [
                item["fields"].get("B", {}).get("value")
                for item in self.ir["instructions"]
            ],
            [567, None, 773, 130],
        )
        self.assertEqual(
            [item["size_bytes"] for item in self.ir["instructions"]],
            [3, 1, 3, 3],
        )
    def test_specification_bit_ranges(self) -> None:
        fields = [item["fields"] for item in self.ir["instructions"]]
        self.assertEqual(fields[0]["A"]["bits"], "0-2")
        self.assertEqual(fields[0]["B"]["bits"], "3-22")
        self.assertEqual(fields[1].keys(), {"A"})
        self.assertEqual(fields[2]["B"]["bits"], "3-17")
        self.assertEqual(fields[3]["B"]["bits"], "3-17")
    def test_machine_code_matches_all_specification_examples(self) -> None:
        self.assertEqual(encode_program(self.instructions), EXPECTED_BYTES)
if __name__ == "__main__":
    unittest.main()