; Bindings__Key

; va 0x2803e8c file off 0x27ffe8c
  0x2803e8c  stp        x30, x21, [sp, #-0x20]!
  0x2803e90  stp        x20, x19, [sp, #0x10]
  0x2803e94  adrp       x21, #0x5956000
  0x2803e98  adrp       x20, #0x561f000
  0x2803e9c  mov        x19, x0
  0x2803ea0  ldrb       w8, [x21, #0x5e6]
  0x2803ea4  ldr        x20, [x20, #0x400]
  0x2803ea8  tbnz       w8, #0, #0x2803ec0
  0x2803eac  adrp       x0, #0x561f000
  0x2803eb0  ldr        x0, [x0, #0x400]
  0x2803eb4  bl         #0x25e09d4
  0x2803eb8  mov        w8, #1
  0x2803ebc  strb       w8, [x21, #0x5e6]
  0x2803ec0  ldr        x0, [x20]
  0x2803ec4  ldr        x19, [x19, #0x30]
  0x2803ec8  ldr        w8, [x0, #0xe4]
  0x2803ecc  cbnz       w8, #0x2803ed4
  0x2803ed0  bl         #0x25e0b50
  0x2803ed4  mov        x0, x19
  0x2803ed8  ldp        x20, x19, [sp, #0x10]
  0x2803edc  ldp        x30, x21, [sp], #0x20
  0x2803ee0  b          #0x2804850   ; -> Unmask
  0x2803ee4  ldr        x0, [x0, #0x18]
  0x2803ee8  ret        
