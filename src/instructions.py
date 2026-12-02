from dataclasses import dataclass
@dataclass(frozen=True)
class InstructionSpec:
    mnemonic: str
    code_a: int
    operand_bits: int | None
    operand_name: str | None
    size_bytes: int
    description: str
    @property
    def operand_max(self) -> int | None:
        if self.operand_bits is None:
            return None
        return (1 << self.operand_bits) - 1
INSTRUCTIONS: dict[str, InstructionSpec] = {
    "LOAD_CONST": InstructionSpec(
        mnemonic="LOAD_CONST",
        code_a=7,
        operand_bits=20,
        operand_name="constant",
        size_bytes=3,
        description="Push the constant B onto the stack.",
    ),
    "LOAD": InstructionSpec(
        mnemonic="LOAD",
        code_a=5,
        operand_bits=None,
        operand_name=None,
        size_bytes=1,
        description=(
            "Pop an address from the stack and push the value stored at that "
            "memory address."
        ),
    ),
    "STORE": InstructionSpec(
        mnemonic="STORE",
        code_a=3,
        operand_bits=15,
        operand_name="address",
        size_bytes=3,
        description="Pop a value from the stack and store it at address B.",
    ),
    "BITREVERSE": InstructionSpec(
        mnemonic="BITREVERSE",
        code_a=6,
        operand_bits=15,
        operand_name="address",
        size_bytes=3,
        description=(
            "Read the value at memory address B, reverse its bits, and push "
            "the result onto the stack."
        ),
    ),
}
def get_instruction(mnemonic: str) -> InstructionSpec:
    return INSTRUCTIONS[mnemonic.upper()]