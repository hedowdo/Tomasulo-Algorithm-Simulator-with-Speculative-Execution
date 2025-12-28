class Instruction:
    def __init__(self, op, rd=None, rs1=None, rs2=None, imm=None, text="", index=0):
        self.op = op
        self.rd = rd
        self.rs1 = rs1
        self.rs2 = rs2
        self.imm = imm
        self.text = text
        self.index = index