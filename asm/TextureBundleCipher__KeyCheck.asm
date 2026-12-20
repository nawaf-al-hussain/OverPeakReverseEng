; TextureBundleCipher__KeyCheck

; va 0x2805408 file off 0x2801408
  0x2805408  stp        x30, x23, [sp, #-0x30]!
  0x280540c  stp        x22, x21, [sp, #0x10]
  0x2805410  stp        x20, x19, [sp, #0x20]
  0x2805414  adrp       x21, #0x5956000
  0x2805418  adrp       x23, #0x561c000
  0x280541c  adrp       x22, #0x561f000
  0x2805420  ldrb       w8, [x21, #0x5e9]
  0x2805424  ldr        x23, [x23, #0x9e0]
  0x2805428  ldr        x22, [x22, #0x400]
  0x280542c  mov        x19, x1
  0x2805430  mov        x20, x0
  0x2805434  tbnz       w8, #0, #0x2805458
  0x2805438  adrp       x0, #0x561c000
  0x280543c  ldr        x0, [x0, #0x9e0]
  0x2805440  bl         #0x25e09d4
  0x2805444  adrp       x0, #0x561f000
  0x2805448  ldr        x0, [x0, #0x400]
  0x280544c  bl         #0x25e09d4
  0x2805450  mov        w8, #1
  0x2805454  strb       w8, [x21, #0x5e9]
  0x2805458  ldr        x0, [x23]
  0x280545c  mov        w1, #0x10
  0x2805460  bl         #0x25e0ac0
  0x2805464  ldr        x8, [x22]
  0x2805468  mov        x21, x0
  0x280546c  ldr        w9, [x8, #0xe4]
  0x2805470  cbnz       w9, #0x2805480
  0x2805474  mov        x0, x8
  0x2805478  bl         #0x25e0b50
  0x280547c  ldr        x8, [x22]
  0x2805480  ldr        x8, [x8, #0xb8]
  0x2805484  mov        w1, wzr
  0x2805488  mov        x2, x21
  0x280548c  mov        w3, wzr
  0x2805490  mov        w4, #0x10
  0x2805494  mov        x5, xzr
  0x2805498  ldr        x0, [x8, #8]
  0x280549c  bl         #0x44b81d4   ; -> BlockCopy
  0x28054a0  mov        x0, x20
  0x28054a4  mov        x1, x19
  0x28054a8  mov        x2, xzr
  0x28054ac  mov        x3, x21
  0x28054b0  mov        w4, wzr
  0x28054b4  mov        w5, #0x10
  0x28054b8  bl         #0x280497c   ; -> Transform
  0x28054bc  mov        x0, x21
  0x28054c0  ldp        x20, x19, [sp, #0x20]
  0x28054c4  ldp        x22, x21, [sp, #0x10]
  0x28054c8  ldp        x30, x23, [sp], #0x30
  0x28054cc  ret        
