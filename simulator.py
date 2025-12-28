from instruction import Instruction
from rob_entry import ROBEntry
from reservation_station import ReservationStation
from opcodes import *

class TomasuloSimulator:
    def __init__(self, instructions, debug=False, memory_data=None):
        self.debug = debug

        self.instructions = instructions
        self.num_instructions = len(instructions)
        self.pc = 0

        self.registers = [[0, None] for _ in range(8)]

        self.cycle = 0
        self.committed_instructions = 0

        self.ROB_SIZE = 8
        self.rob = [ROBEntry() for _ in range(self.ROB_SIZE)]
        self.rob_head = 0
        self.rob_tail = 0
        self.rob_count = 0

        self.rs_list = [
            ReservationStation("ALU1"),
            ReservationStation("ALU2"),
            ReservationStation("ALU3"),
            ReservationStation("ALU4"),
        ]

        self.callret_rs = ReservationStation("CALLRET")

        self.load_rs = [
            ReservationStation("LOAD1"),
            ReservationStation("LOAD2"),
        ]
        self.store_rs = [
            ReservationStation("STORE1"),
        ]

        self.memory = [0] * 65536
        if memory_data:
            for addr, val in memory_data.items():
                self.memory[addr] = val & 0xFFFF

        self.pending_ret_rob = None


    def is_callret_op(self, op):
        return op in (OP_CALL, OP_RET)

    def is_alu_op(self, op):
        return op in (OP_ADD, OP_SUB, OP_NAND, OP_MUL)

    def get_alu_latency(self, op):
        if op == OP_MUL:
            return 12
        elif op == OP_NAND:
            return 1
        else:
            return 2

    def rob_is_full(self):
        return self.rob_count == self.ROB_SIZE

    def rob_alloc(self):
        if self.rob_is_full():
            return None
        idx = self.rob_tail
        self.rob[idx] = ROBEntry()
        self.rob[idx].busy = True
        self.rob_tail = (self.rob_tail + 1) % self.ROB_SIZE
        self.rob_count += 1
        return idx


    def commit_stage(self):

        if self.rob_count == 0:
            return

        head = self.rob_head
        entry = self.rob[head]

        if not entry.busy or not entry.ready:
            return

        if entry.op == OP_RET:
            self.pc = entry.value
            self.pending_ret_rob = None

        if entry.dest_reg not in (None, 0):
            if self.registers[entry.dest_reg][1] == head:
                self.registers[entry.dest_reg][0] = entry.value
                self.registers[entry.dest_reg][1] = None

        if entry.op == OP_STORE:
            if hasattr(entry, "address") and entry.address is not None:
                self.memory[entry.address] = entry.value & 0xFFFF

        entry.commit_cycle = self.cycle

        entry.busy = False
        entry.ready = False
        entry.op = None
        entry.dest_reg = None
        entry.value = None

        self.rob_head = (self.rob_head + 1) % self.ROB_SIZE
        self.rob_count -= 1
        self.committed_instructions += 1


    def write_stage(self):
        pass


    def execute_stage(self):

        for rs in self.rs_list:
            if not rs.busy:
                continue

            rob_entry = self.rob[rs.dest_rob]

            if not rs.executing:
                if rs.Qj is None and rs.Qk is None:
                    rs.executing = True
                    rs.remaining_cycles = self.get_alu_latency(rs.op)
                    rob_entry.exec_start_cycle = self.cycle
                else:
                    continue

            if rs.remaining_cycles > 0:
                rs.remaining_cycles -= 1
                if rs.remaining_cycles > 0:
                    continue

            v1 = rs.Vj or 0
            v2 = rs.Vk or 0
            if rs.op == OP_ADD:
                result = (v1 + v2) & 0xFFFF
            elif rs.op == OP_SUB:
                result = (v1 - v2) & 0xFFFF
            elif rs.op == OP_NAND:
                result = (~(v1 & v2)) & 0xFFFF
            elif rs.op == OP_MUL:
                result = (v1 * v2) & 0xFFFF
            else:
                result = 0

            rob_entry.value = result
            rob_entry.ready = True
            rob_entry.exec_end_cycle = self.cycle
            rob_entry.write_cycle = self.cycle

            self.broadcast_result(rs.dest_rob, result)

            self.clear_rs(rs)

        for rs in self.load_rs:
            if not rs.busy:
                continue

            rob_entry = self.rob[rs.dest_rob]

            if not rs.executing:
                if rs.Qj is None:
                    rs.executing = True
                    rs.remaining_cycles = 2
                    rob_entry.exec_start_cycle = self.cycle
                continue

            if rs.remaining_cycles > 0:
                rs.remaining_cycles -= 1
                if rs.remaining_cycles > 0:
                    continue

            if rs.address is None:
                rs.address = (rs.Vj + rs.offset) & 0xFFFF
                rs.remaining_cycles = 4
                continue

            value = self.memory[rs.address]
            rob_entry.value = value
            rob_entry.ready = True
            rob_entry.exec_end_cycle = self.cycle
            rob_entry.write_cycle = self.cycle

            self.broadcast_result(rs.dest_rob, value)

            self.clear_load_store_rs(rs)

        for rs in self.store_rs:
            if not rs.busy:
                continue

            rob_entry = self.rob[rs.dest_rob]

            if not rs.executing:
                if rs.Qj is None and rs.Qk is None:
                    rs.executing = True
                    rs.remaining_cycles = 2
                    rob_entry.exec_start_cycle = self.cycle
                continue

            if rs.remaining_cycles > 0:
                rs.remaining_cycles -= 1
                if rs.remaining_cycles > 0:
                    continue

            if rs.address is None:
                rs.address = (rs.Vj + rs.offset) & 0xFFFF
                rs.remaining_cycles = 4
                continue

            rob_entry.value = rs.Vk
            rob_entry.address = rs.address
            rob_entry.ready = True
            rob_entry.exec_end_cycle = self.cycle
            rob_entry.write_cycle = self.cycle

            self.clear_load_store_rs(rs)

        rs = self.callret_rs
        if rs.busy:
            self.execute_callret(rs)


    def broadcast_result(self, rob_idx, value):
        for other in self.rs_list:
            if other.busy:
                if other.Qj == rob_idx:
                    other.Vj = value
                    other.Qj = None
                if other.Qk == rob_idx:
                    other.Vk = value
                    other.Qk = None

        for other in self.load_rs + self.store_rs:
            if other.busy:
                if other.Qj == rob_idx:
                    other.Vj = value
                    other.Qj = None
                if other.Qk == rob_idx:
                    other.Vk = value
                    other.Qk = None

        if self.callret_rs.busy:
            if self.callret_rs.Qj == rob_idx:
                self.callret_rs.Vj = value
                self.callret_rs.Qj = None


    def clear_rs(self, rs):
        rs.busy = False
        rs.op = None
        rs.Vj = rs.Vk = None
        rs.Qj = rs.Qk = None
        rs.dest_rob = None
        rs.executing = False
        rs.remaining_cycles = 0


    def clear_load_store_rs(self, rs):
        rs.busy = False
        rs.op = None
        rs.Vj = rs.Vk = None
        rs.Qj = rs.Qk = None
        rs.address = None
        rs.offset = None
        rs.dest_rob = None
        rs.executing = False
        rs.remaining_cycles = 0


    def execute_callret(self, rs):

        rob_entry = self.rob[rs.dest_rob]

        if not rs.executing:
            if rs.Qj is None:
                rs.executing = True
                rs.remaining_cycles = 1
                rob_entry.exec_start_cycle = self.cycle
            else:
                return

        if rs.remaining_cycles > 0:
            rs.remaining_cycles -= 1
            if rs.remaining_cycles > 0:
                return

        if rs.op == OP_CALL:
            result = rs.Vj
            rob_entry.value = result
            rob_entry.ready = True
            rob_entry.exec_end_cycle = self.cycle
            rob_entry.write_cycle = self.cycle
            self.broadcast_result(rs.dest_rob, result)

        else:
            target = rs.Vj
            rob_entry.value = target
            rob_entry.ready = True
            rob_entry.exec_end_cycle = self.cycle
            rob_entry.write_cycle = self.cycle

        self.clear_rs(rs)


    def issue_stage(self):

        if self.pending_ret_rob is not None:
            return

        if self.pc >= self.num_instructions:
            return

        instr = self.instructions[self.pc]

        if self.is_callret_op(instr.op):
            if self.callret_rs.busy:
                return
            self.issue_callret(instr)
            return

        if instr.op == OP_LOAD or instr.op == OP_STORE:
            self.issue_load_store(instr)
            return

        if self.is_alu_op(instr.op):
            self.issue_alu(instr)
            return


    def issue_callret(self, instr):
        rs = self.callret_rs

        rob_index = self.rob_alloc()
        if rob_index is None:
            return

        rob_entry = self.rob[rob_index]
        rob_entry.op = instr.op
        rob_entry.issue_cycle = self.cycle
        rob_entry.ready = False

        rs.busy = True
        rs.op = instr.op
        rs.dest_rob = rob_index
        rs.Vj = None
        rs.Qj = None

        if instr.op == OP_CALL:
            return_addr = self.pc + 1
            rs.Vj = return_addr

            self.registers[1][1] = rob_index

            target = self.pc + 1 + instr.imm
            self.pc = target

        else:
            r1_val, r1_tag = self.registers[1]
            if r1_tag is None:
                rs.Vj = r1_val
            else:
                prod = self.rob[r1_tag]
                if prod.ready:
                    rs.Vj = prod.value
                else:
                    rs.Qj = r1_tag

            self.pc += 1
            self.pending_ret_rob = rob_index


    def issue_load_store(self, instr):

        target_list = self.load_rs if instr.op == OP_LOAD else self.store_rs

        free_rs = None
        for rs in target_list:
            if not rs.busy:
                free_rs = rs
                break

        if free_rs is None:
            return

        rob_index = self.rob_alloc()
        if rob_index is None:
            return

        rob_entry = self.rob[rob_index]
        rob_entry.op = instr.op
        rob_entry.issue_cycle = self.cycle
        rob_entry.ready = False

        if instr.op == OP_LOAD:
            rob_entry.dest_reg = instr.rd
            if instr.rd != 0:
                self.registers[instr.rd][1] = rob_index
        else:
            rob_entry.dest_reg = None

        rs = free_rs
        rs.busy = True
        rs.op = instr.op
        rs.dest_rob = rob_index

        base_val, base_tag = self.registers[instr.rs1]
        if base_tag is None:
            rs.Vj = base_val
        else:
            prod = self.rob[base_tag]
            if prod.ready:
                rs.Vj = prod.value
            else:
                rs.Qj = base_tag

        if instr.op == OP_STORE:
            val, tag = self.registers[instr.rs2]
            if tag is None:
                rs.Vk = val
            else:
                prod = self.rob[tag]
                if prod.ready:
                    rs.Vk = prod.value
                else:
                    rs.Qk = tag

        rs.offset = instr.imm
        rs.address = None

        self.pc += 1


    def issue_alu(self, instr):

        free_rs = None
        for rs in self.rs_list:
            if not rs.busy:
                free_rs = rs
                break
        if free_rs is None:
            return

        rob_index = self.rob_alloc()
        if rob_index is None:
            return

        rob_entry = self.rob[rob_index]
        rob_entry.op = instr.op
        rob_entry.dest_reg = instr.rd
        rob_entry.issue_cycle = self.cycle
        rob_entry.ready = False

        if instr.rd != 0:
            self.registers[instr.rd][1] = rob_index

        rs = free_rs
        rs.busy = True
        rs.op = instr.op
        rs.dest_rob = rob_index

        if instr.rs1 == 0:
            rs.Vj = 0
        else:
            val, tag = self.registers[instr.rs1]
            if tag is None:
                rs.Vj = val
            else:
                prod = self.rob[tag]
                if prod.ready:
                    rs.Vj = prod.value
                else:
                    rs.Qj = tag

        if instr.rs2 == 0:
            rs.Vk = 0
        else:
            val, tag = self.registers[instr.rs2]
            if tag is None:
                rs.Vk = val
            else:
                prod = self.rob[tag]
                if prod.ready:
                    rs.Vk = prod.value
                else:
                    rs.Qk = tag

        self.pc += 1


    def cycle_(self):
        self.cycle += 1
        self.commit_stage()
        self.write_stage()
        self.execute_stage()
        self.issue_stage()

        if self.debug:
            self.debug_print()


    def run(self, max_cycles=200):
        while self.committed_instructions < self.num_instructions and self.cycle < max_cycles:
            self.cycle_()

        print("\n" + "=" * 60)
        print("Simulation finished at cycle", self.cycle)
        print("Committed instructions:", self.committed_instructions, "/", self.num_instructions)
        print("=" * 60)


    def debug_print(self):
        print("=" * 60)
        print(f"CYCLE {self.cycle}  |  PC={self.pc}  |  committed={self.committed_instructions}")

        print("- ROB ------------------------------")
        for i, e in enumerate(self.rob):
            if e.busy:
                print(f"[{i:02}] op={e.op} dest={e.dest_reg} ready={e.ready} "
                      f"val={e.value} iss={e.issue_cycle} est={e.exec_start_cycle} "
                      f"eet={e.exec_end_cycle} w={e.write_cycle} c={e.commit_cycle}")
            else:
                print(f"[{i:02}] <free>")

        print("- ALU RS ---------------------------")
        for rs in self.rs_list:
            if rs.busy:
                print(f"{rs.name}: op={rs.op} Vj={rs.Vj} Qj={rs.Qj} Vk={rs.Vk} Qk={rs.Qk} "
                      f"exec={rs.executing} rem={rs.remaining_cycles}")
            else:
                print(f"{rs.name}: <idle>")

        print("- LOAD RS --------------------------")
        for rs in self.load_rs:
            if rs.busy:
                print(f"{rs.name}: Vj={rs.Vj} Qj={rs.Qj} off={rs.offset} addr={rs.address}")
            else:
                print(f"{rs.name}: <idle>")

        print("- STORE RS -------------------------")
        for rs in self.store_rs:
            if rs.busy:
                print(f"{rs.name}: Vj={rs.Vj} Qj={rs.Qj} Vk={rs.Vk} Qk={rs.Qk} off={rs.offset} addr={rs.address}")
            else:
                print(f"{rs.name}: <idle>")

        print("- REGISTERS ------------------------")
        for i in range(8):
            val, tag = self.registers[i]
            print(f"R{i}: {val} [{tag}]")
        print("=" * 60)

