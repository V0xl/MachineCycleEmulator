
#ΣΧΕΔΙΑΣΗ ΜΝΗΜΗΣ RAM (ΑΓΓΕΛΟΣ ΣΙΤΑΡΟΠΟΥΛΟΣ - p3260185)
class RAM:
    #Δημιουργία RAM 256 θέσεων με default τιμή "00"
    def __init__(self):
        self.memory = {f"{i:02X}": "00" for i in range(256)}

    def limits_address(self, address, value):    #Γράφει ένα byte στη RAM
        if type(address) is not int or address < 0 or address > 255:
            raise ValueError("Η διεύθυνση πρέπει να είναι από 0 έως 255")

        if not isinstance(value, str) or len(value) != 2:
            raise ValueError("Η τιμή πρέπει να είναι hex (00 έως FF)")

        for b in value:
            if b not in "0123456789ABCDEFabcdef":
                raise ValueError("Μη έγκυρη HEX τιμή.")

        self.memory[f"{address:02X}"] = value.upper()

    def reading(self, address):      #Διαβάζει ένα byte από τη RAM
        if type(address) is not int or address < 0 or address > 255:
            raise ValueError("Η διεύθυνση πρέπει να είναι από 0 έως 255")
        return self.memory[f"{address:02X}"]

    def show(self):      #Εμφάνιση όλης της RAM
        for address, value in self.memory.items():
            print(f"{address}: {value}")


#ΚΑΤΑΧΩΡΗΤΕΣ
class Registers:
    def __init__(self):
        self.registers = {f"R{i:X}": "00" for i in range(16)}
        self.PC = "00"
        self.IR = "0000"

    def checking(self, register, value):     #Εγγραφή σε καταχωρητή
        if register not in self.registers:
            raise ValueError("Μη έγκυρος καταχωρητής")

        if register == "R0":
            raise ValueError("Ο R0 είναι κλειδωμένος")

        if not isinstance(value, str) or len(value) != 2:
            raise ValueError("Μη έγκυρη HEX τιμή καταχωρητή")

        for b in value:
            if b not in "0123456789ABCDEFabcdef":
                raise ValueError("Μη έγκυρη HEX τιμή.")

        self.registers[register] = value.upper()

    def reading(self, register):
        if register not in self.registers:
            raise ValueError("Μη έγκυρος καταχωρητής.")
        return self.registers[register]


# --------- ALU (ΘΕΟΧΑΡΗΣ ΠΑΣΤΡΑΣ - p3260159) -------

#signed/any ακέραιος -> 8-bit bit pattern (0..255), wrap around με bitwise AND στην τιμη 255
def to_byte(value):
    return value & 0xFF

#8-bit (0..255) -> προσημασμένος ακέραιος (-128..127)
def to_signed(byte):
    return byte - 256 if byte >= 128 else byte

#ADD σε συμπλήρωμα ως προς 2
def alu_add(a, b):
    return to_byte(to_signed(a) + to_signed(b))

#SUB a-b σε συμπλήρωμα ως προς 2
def alu_sub(a, b):
    return to_byte(to_signed(a) - to_signed(b))


#ΕΠΕΞΕΡΓΑΣΤΗΣ 
class CPU:
    def __init__(self):
        self.reset_cpu()
        print("RESET CPU: ΟΛΟΚΛΗΡΩΘΗΚΕ")

    def reset_cpu(self):      #Επαναφέρει όλους τους καταχωρητές στο μηδέν και καθαρίζει τη RAM.
        self.ram = RAM()
        self.registers = Registers()
        self.cycle = 0      #Μεταβλητή που αντιπροσωπεύει τον μετρητή των κύκλων του επεξεργαστή (CPU).
        self.halted = False

    def load_program(self, program):     #Φορτώνει τις εντολές στη RAM. Επειδή κάθε θέση της RAM χωράει μόνο δύο HEX ψηφία χωρίζουμε κάθε εντολή σε δύο κομμάτια.
        if len(program) > 128:
            raise ValueError("Το πρόγραμμα δεν χωράει στη μνήμη RAM")

        for entoli in program:
            if not isinstance(entoli, str) or len(entoli) != 4:
                raise ValueError("Η εντολή πρέπει να έχει 4 HEX ψηφία.")

            for b in entoli:
                if b not in "0123456789ABCDEFabcdef":
                    raise ValueError("Μη έγκυρη HEX εντολή")

        self.reset_cpu()     #Καθαρή κατάσταση πριν από κάθε πρόγραμμα

        address = 0
        for entoli in program:
            self.ram.limits_address(address, entoli[:2])
            self.ram.limits_address(address + 1, entoli[2:])
            address += 2

        print("Το πρόγραμμα φορτώθηκε στη RAM")

    #---------- Πρόσβαση σε μνήμη και καταχωρητές με ακέραιους -------

    def mem_read(self, addr):
        return int(self.ram.reading(addr), 16)

    def mem_write(self, addr, value):
        self.ram.limits_address(addr, f"{value:02X}")

    def read_reg(self, n):     #Ο R0 είναι πάντα 0
        return int(self.registers.reading(f"R{n:X}"), 16)

    def write_reg(self, n, value):     #Εγγραφή στον R0 αγνοείται
        if n == 0:
            return
        self.registers.checking(f"R{n:X}", f"{to_byte(value):02X}")

    #-------- Κύκλος εντολής ----------

    def fetch(self):
        address = int(self.registers.PC, 16)
        if address < 0 or address > 254:
            raise ValueError("Μη έγκυρη διεύθυνση εντολής.")

        #Διάβασμα των δύο διαδοχικών bytes από τις διευθύνσεις PC και PC + 1
        byte1=self.ram.reading(address)
        byte2=self.ram.reading(address + 1)
        
        self.registers.IR=byte1 + byte2   #Ένωση των δύο bytes και αποθήκευση στον IR
        
        print(f"FETCH: PC={self.registers.PC},  IR={self.registers.IR}")

        # Αύξηση του PC κατά 2, με αναδίπλωση στα 8 bit
        
        self.registers.PC = f"{(address + 2) % 256:02X}"

        return self.registers.IR

    def decode(self):     #Επιστρέφει (opcode, operands) όπως τα θέλει η execute()
        ir = self.registers.IR
        opcode = int(ir[0], 16)
        operands = {
            "R": int(ir[1], 16),
            "S": int(ir[2], 16),
            "T": int(ir[3], 16),
            "XY": int(ir[2:], 16),
            "AB": int(ir[2:], 16),
        }
        print(f"DECODE: Opcode={ir[0]},  Operand1={ir[1]},  Operand2={ir[2]},  Operand3={ir[3]}")
        return opcode, operands

    #Ο PC έχει ήδη αυξηθεί κατά 2 στο fetch()
    def execute(self, opcode, operands):
        R = operands["R"]
        S = operands["S"]
        T = operands["T"]
        XY = operands["XY"]
        AB = operands["AB"]

        if opcode == 0x1:      # 1RXY: R <- RAM[XY]
            self.write_reg(R, self.mem_read(XY))
        elif opcode == 0x2:    # 2RAB: R <- AB
            self.write_reg(R, AB)
        elif opcode == 0x3:    # 3RXY: RAM[XY] <- R
            self.mem_write(XY, self.read_reg(R))
        elif opcode == 0x4:    # 40RS: αντιγραφή (3ο ψηφίο -> 4ο ψηφίο)
            self.write_reg(T, self.read_reg(S))
        elif opcode == 0x5:    # 5RST: R <- S + T
            self.write_reg(R, alu_add(self.read_reg(S), self.read_reg(T)))
        elif opcode == 0x6:    # 6RST: R <- S - T
            self.write_reg(R, alu_sub(self.read_reg(S), self.read_reg(T)))
        elif opcode == 0xB:    # BRXY: αν R == R0 τότε PC <- XY
            if self.read_reg(R) == self.read_reg(0):
                self.registers.PC = f"{XY:02X}"
        elif opcode == 0xC:    # C000: HALT
            self.halted = True
        else:
            raise ValueError(f"Άγνωστος opcode: {opcode:X}")

    def memory_dump(self):
            print("MEMORY DUMP")
            count = 0
            for address in range(256):
                print(self.ram.reading(address), end=" ")
                count += 1
                if count == 16:
                    print()
                    count = 0

    def run_simulator(self, program, max_cycles=10000):
        self.load_program(program)

        #Τρέχει μέχρι HALT (το max_cycles προστατεύει από ατέρμονο βρόχο)
        while not self.halted and self.cycle < max_cycles:
            self.cycle += 1
            print(f"\n========== CYCLE {self.cycle} ==========")
            self.fetch()
            opcode, operands = self.decode()
            self.execute(opcode, operands)
            print(f"Επόμενος PC: {self.registers.PC}")
            print(f"Καταχωρητές: { {r: v for r, v in self.registers.registers.items() if v != '00'} }")

        if not self.halted:
            print("\nΔιακοπή: ξεπεράστηκε το όριο κύκλων")

        print("\nΤέλος προσομοίωσης")
        print(f"Συνολικοί κύκλοι: {self.cycle}")
        self.memory_dump()


# ---------- ΣΕΝΑΡΙΑ ΕΛΕΓΧΟΥ (ΙΩΑΝΝΗΣ ΚΑΛΛΙΠΟΖΗΣ - p3260064) ----------

#Σενάριο 1: X * Y με επαναλαμβανόμενες προσθέσεις. Αποτέλεσμα στη RAM[60]
def multiply(cpu, x, y):
    program = [
        f"22{x:02X}",   # 00: LOAD R2, X   (πολλαπλασιαστέος)
        f"21{y:02X}",   # 02: LOAD R1, Y   (μετρητής επαναλήψεων)
        "2401",         # 04: LOAD R4, 01  (βήμα μείωσης)
        "B10E",         # 06: αν R1 == 0 -> άλμα στο 0E
        "5332",         # 08: ADD R3 = R3 + R2
        "6114",         # 0A: SUB R1 = R1 - R4
        "B006",         # 0C: άλμα χωρίς συνθήκη στο 06
        "3360",         # 0E: STORE R3 -> RAM[60]
        "C000",         # 10: HALT
    ]
    cpu.run_simulator(program)
    return cpu.mem_read(0x60)


#Σενάριο 2: μεγαλύτερος από τους RAM[70], RAM[71]. Αποτέλεσμα στη RAM[72]
def maximum(cpu, x, y):
    program = [
        "1170",         # 00: LOAD R1, [70]  (A)
        "1271",         # 02: LOAD R2, [71]  (B)
        "4015",         # 04: MOVE R1 -> R5  (αντίγραφο του A)
        "4026",         # 06: MOVE R2 -> R6  (αντίγραφο του B)
        "2301",         # 08: LOAD R3, 01    (βήμα μείωσης)
        "B114",         # 0A: αν R1 == 0 -> άλμα στο 14 (μεγαλύτερος ή ίσος ο B)
        "B218",         # 0C: αν R2 == 0 -> άλμα στο 18 (μεγαλύτερος ο A)
        "6113",         # 0E: SUB R1 = R1 - R3
        "6223",         # 10: SUB R2 = R2 - R3
        "B00A",         # 12: άλμα χωρίς συνθήκη στο 0A
        "3672",         # 14: STORE R6 -> RAM[72]
        "C000",         # 16: HALT
        "3572",         # 18: STORE R5 -> RAM[72]
        "C000",         # 1A: HALT
    ]
    #Γέμισμα με "0000" ώστε τα δεδομένα A, B να φορτωθούν στις θέσεις 70 και 71
    program += ["0000"] * (0x70 // 2 - len(program))
    program.append(f"{x:02X}{y:02X}")
    cpu.run_simulator(program)
    return cpu.mem_read(0x72)


#Διαβάζει ακέραιο 0..255 από τον χρήστη
def read_number(message):
    while True:
        text = input(message).strip()
        if text.isdecimal() and int(text) <= 255:
            return int(text)
        print("Δώσε ακέραιο από 0 έως 255.")


# ΚΥΡΙΟ ΠΡΟΓΡΑΜΜΑ
if __name__ == "__main__":
    choice = input("1: Πολλαπλασιασμός, 2: Μέγιστος, Enter: δικό σου πρόγραμμα: ").strip()

    if choice == "1" or choice == "2":
        x = read_number("Δώσε τον πρώτο αριθμό (0-255): ")
        y = read_number("Δώσε τον δεύτερο αριθμό (0-255): ")
        if choice == "1":
            result = multiply(CPU(), x, y)
            print(f"{x} * {y} = {result}  (RAM[60])")
        else:
            result = maximum(CPU(), x, y)
            print(f"max({x}, {y}) = {result}  (RAM[72])")
        raise SystemExit

    program = []

    while True:
        a = input("Δώσε μια εντολή σε HEX ή STOP: ").strip().upper()

        if a == "STOP":
            break

        if len(a) != 4 or any(b not in "0123456789ABCDEF" for b in a):
            print("Η εντολή πρέπει να έχει 4 HEX ψηφία.")
            continue

        if len(program) == 128:
            print("Η μνήμη είναι γεμάτη.")
            break

        program.append(a)

    cpu = CPU()
    cpu.run_simulator(program)
