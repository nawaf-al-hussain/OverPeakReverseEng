; InitializeArray_real

; va 0x25ec500 file off 0x25e8500
  0x25ec500  str        x30, [sp, #-0x30]!
  0x25ec504  stp        x22, x21, [sp, #0x10]
  0x25ec508  stp        x20, x19, [sp, #0x20]
  0x25ec50c  ldr        x21, [x0]
  0x25ec510  mov        x19, x0
  0x25ec514  mov        x20, x1
  0x25ec518  mov        x0, x21
  0x25ec51c  bl         #0x261c160
  0x25ec520  ldr        x8, [x21, #0x40]
  0x25ec524  mov        w21, w0
  0x25ec528  add        x0, x8, #0x20
  0x25ec52c  bl         #0x263c14c
  0x25ec530  mov        x22, x0
  0x25ec534  bl         #0x263c3b4
  0x25ec538  tbnz       w0, #0, #0x25ec5a4
  0x25ec53c  ldrb       w8, [x22, #0xa]
  0x25ec540  lsl        w8, w8, #0x10
  0x25ec544  cmp        w8, #0x110, lsl #12
  0x25ec548  b.ne       #0x25ec56c
  0x25ec54c  mov        x0, x22
  0x25ec550  bl         #0x263c3b0
  0x25ec554  cbz        x0, #0x25ec5a4
  0x25ec558  mov        x0, x22
  0x25ec55c  bl         #0x263c3b0
  0x25ec560  add        x8, x0, #0x135
  0x25ec564  ldrh       w8, [x8]
  0x25ec568  tbnz       w8, #5, #0x25ec5a4
  0x25ec56c  ldr        x8, [x20, #8]
  0x25ec570  ldrb       w8, [x8, #9]
  0x25ec574  tbz        w8, #0, #0x25ec5b8
  0x25ec578  ldr        w8, [x19, #0x18]
  0x25ec57c  mov        x0, x20
  0x25ec580  mul        w21, w21, w8
  0x25ec584  bl         #0x263f3f8
  0x25ec588  mov        x1, x0
  0x25ec58c  add        x0, x19, #0x20
  0x25ec590  mov        x2, x21
  0x25ec594  ldp        x20, x19, [sp, #0x20]
  0x25ec598  ldp        x22, x21, [sp, #0x10]
  0x25ec59c  ldr        x30, [sp], #0x30
  0x25ec5a0  b          #0x52f6fb0
  0x25ec5a4  adrp       x0, #0xdf7000
  0x25ec5a8  add        x0, x0, #0x84c
  0x25ec5ac  adrp       x1, #0xdc5000
  0x25ec5b0  add        x1, x1, #0x320
  0x25ec5b4  b          #0x25ec5c8
  0x25ec5b8  adrp       x0, #0xdce000
  0x25ec5bc  add        x0, x0, #0x4a8
  0x25ec5c0  adrp       x1, #0xdce000
  0x25ec5c4  add        x1, x1, #0x4b5
