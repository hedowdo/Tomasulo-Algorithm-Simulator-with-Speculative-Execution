from instruction import Instruction
from rob_entry import ROBEntry
from reservation_station import ReservationStation
from opcodes import *
from simulator import TomasuloSimulator


if __name__ == "__main__":

    # Program:
    #   0: ADD R1, R0, R0
    #   1: LOAD R2, 100(R1)
    #   2: ADD R3, R2, R2
    #   3: CALL +4
    #   4: LOAD R4, 200(R1)
    #   5: SUB R5, R4, R3
    #   6: STORE R5, 300(R1)
    #   7: NAND R6, R5, R5
    #   8: ADD R7, R2, R3
    #   9: MUL R2, R7, R2
    #  10: STORE R2, 200(R1)
    #  11: RET
    #  12: LOAD R3, 300(R1)
    #  13: ADD R7, R3, R6
    #  14: MUL R4, R7, R7

    prog = [
        Instruction(op=OP_ADD, rd=1, rs1=0, rs2=0, text="ADD R1,R0,R0", index=0),
        Instruction(op=OP_LOAD, rd=2, rs1=1, imm=100, text="LOAD R2,100(R1)", index=1),
        Instruction(op=OP_ADD, rd=3, rs1=2, rs2=2, text="ADD R3,R2,R2", index=2),
        Instruction(op=OP_CALL, imm=4, text="CALL +4", index=3),
        Instruction(op=OP_LOAD, rd=4, rs1=1, imm=200, text="LOAD R4,200(R1)", index=4),
        Instruction(op=OP_SUB, rd=5, rs1=4, rs2=3, text="SUB R5,R4,R3", index=5),
        Instruction(op=OP_STORE, rs1=1, rs2=5, imm=300, text="STORE R5,300(R1)", index=6),
        Instruction(op=OP_NAND, rd=6, rs1=5, rs2=5, text="NAND R6,R5,R5", index=7),
        Instruction(op=OP_ADD, rd=7, rs1=2, rs2=3, text="ADD R7,R2,R3", index=8),
        Instruction(op=OP_MUL, rd=2, rs1=7, rs2=2, text="MUL R2,R7,R2", index=9),
        Instruction(op=OP_STORE, rs1=1, rs2=2, imm=200, text="STORE R2,200(R1)", index=10),
        Instruction(op=OP_RET, text="RET", index=11),
        Instruction(op=OP_LOAD, rd=3, rs1=1, imm=300, text="LOAD R3,300(R1)", index=12),
        Instruction(op=OP_ADD, rd=7, rs1=3, rs2=6, text="ADD R7,R3,R6", index=13),
        Instruction(op=OP_MUL, rd=4, rs1=7, rs2=7, text="MUL R4,R7,R7", index=14),
    ]

    memory_data = {
        100: 10,
        200: 50,
        300: 0
    }

    print("Running Tomasulo Simulator with Comprehensive test program")
    print("=" * 60)
    print("Program (15 instructions):")
    print("  0: ADD R1,R0,R0")
    print("  1: LOAD R2,100(R1)")
    print("  2: ADD R3,R2,R2")
    print("  3: CALL +4")
    print("  4: LOAD R4,200(R1)")
    print("  5: SUB R5,R4,R3")
    print("  6: STORE R5,300(R1)")
    print("  7: NAND R6,R5,R5")
    print("  8: ADD R7,R2,R3")
    print("  9: MUL R2,R7,R2")
    print(" 10: STORE R2,200(R1)")
    print(" 11: RET  ")
    print(" 12: LOAD R3,300(R1) ")
    print(" 13: ADD R7,R3,R6 ")
    print(" 14: MUL R4,R7,R7")
    print("Initial Memory:")
    print("  MEM[100] = 10")
    print("  MEM[200] = 50")
    print("  MEM[300] = 0")
    print("Expected execution order:")
    print("  0 -> 1 -> 2 -> 3 -> 8 -> 9 -> 10 -> 11 -> 4 -> 5 -> 6 -> 7 -> 12 -> 13 -> 14")
    print("=" * 60)

    sim = TomasuloSimulator(prog, debug=False, memory_data=memory_data)
    sim.run(max_cycles=300)

    print("\n" + "=" * 60)
    print("FINAL STATE:")
    print(f"Total cycles: {sim.cycle}")
    print(f"Instructions committed: {sim.committed_instructions}")
    print("\nFinal Register Values:")
    for i in range(8):
        print(f"  R{i} = {sim.registers[i][0]} (0x{sim.registers[i][0]:04X})")
    print("\nFinal Memory Values:")
    print(f"  MEM[100] = {sim.memory[100]}")
    print(f"  MEM[200] = {sim.memory[200]}")
    print(f"  MEM[300] = {sim.memory[300]}")
    print("=" * 60)
