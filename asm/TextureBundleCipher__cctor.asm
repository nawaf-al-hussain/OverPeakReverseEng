; TextureBundleCipher__cctor

; va 0x2805f38 file off 0x2801f38
  0x2805f38  str        x30, [sp, #-0x40]!
  0x2805f3c  stp        x24, x23, [sp, #0x10]
  0x2805f40  stp        x22, x21, [sp, #0x20]
  0x2805f44  stp        x20, x19, [sp, #0x30]
  0x2805f48  adrp       x22, #0x561c000
  0x2805f4c  adrp       x19, #0x561f000
  0x2805f50  adrp       x24, #0x5956000
  0x2805f54  adrp       x20, #0x561f000
  0x2805f58  adrp       x23, #0x561f000
  0x2805f5c  adrp       x21, #0x561f000
  0x2805f60  ldr        x22, [x22, #0x9e0]
  0x2805f64  ldr        x19, [x19, #0x6a8]
  0x2805f68  ldr        x20, [x20, #0x400]
  0x2805f6c  ldrb       w8, [x24, #0x5f5]
  0x2805f70  ldr        x23, [x23, #0x6b0]
  0x2805f74  ldr        x21, [x21, #0x6b8]
  0x2805f78  tbnz       w8, #0, #0x2805fc0
  0x2805f7c  adrp       x0, #0x561c000
  0x2805f80  ldr        x0, [x0, #0x9e0]
  0x2805f84  bl         #0x25e09d4
  0x2805f88  adrp       x0, #0x561f000
  0x2805f8c  ldr        x0, [x0, #0x400]
  0x2805f90  bl         #0x25e09d4
  0x2805f94  adrp       x0, #0x561f000
  0x2805f98  ldr        x0, [x0, #0x6b0]
  0x2805f9c  bl         #0x25e09d4
  0x2805fa0  adrp       x0, #0x561f000
  0x2805fa4  ldr        x0, [x0, #0x6a8]
  0x2805fa8  bl         #0x25e09d4
  0x2805fac  adrp       x0, #0x561f000
  0x2805fb0  ldr        x0, [x0, #0x6b8]
  0x2805fb4  bl         #0x25e09d4
  0x2805fb8  mov        w8, #1
  0x2805fbc  strb       w8, [x24, #0x5f5]
  0x2805fc0  ldr        x0, [x22]
  0x2805fc4  mov        w1, #8
  0x2805fc8  bl         #0x25e0ac0
  0x2805fcc  ldr        x1, [x19]
  0x2805fd0  mov        x2, xzr
  0x2805fd4  mov        x19, x0
  0x2805fd8  bl         #0x43bf3d4   ; -> InitializeArray
  0x2805fdc  ldr        x8, [x20]
  0x2805fe0  mov        x1, x19
  0x2805fe4  ldr        x8, [x8, #0xb8]
  0x2805fe8  str        x19, [x8]
  0x2805fec  ldr        x8, [x20]
  0x2805ff0  ldr        x0, [x8, #0xb8]
  0x2805ff4  bl         #0x25e0980
  0x2805ff8  ldr        x0, [x22]
  0x2805ffc  mov        w1, #0x10
  0x2806000  bl         #0x25e0ac0
  0x2806004  ldr        x1, [x23]
  0x2806008  mov        x2, xzr
  0x280600c  mov        x19, x0
  0x2806010  bl         #0x43bf3d4   ; -> InitializeArray
  0x2806014  ldr        x8, [x20]
  0x2806018  mov        x1, x19
  0x280601c  ldr        x0, [x8, #0xb8]
  0x2806020  str        x19, [x0, #8]!
  0x2806024  bl         #0x25e0980
  0x2806028  ldr        x0, [x22]
  0x280602c  mov        w1, #0x20
  0x2806030  bl         #0x25e0ac0
  0x2806034  ldr        x1, [x21]
  0x2806038  mov        x2, xzr
  0x280603c  mov        x19, x0
  0x2806040  bl         #0x43bf3d4   ; -> InitializeArray
  0x2806044  ldr        x8, [x20]
  0x2806048  mov        x1, x19
  0x280604c  ldp        x22, x21, [sp, #0x20]
  0x2806050  ldr        x0, [x8, #0xb8]
  0x2806054  ldp        x24, x23, [sp, #0x10]
  0x2806058  str        x19, [x0, #0x10]!
  0x280605c  ldp        x20, x19, [sp, #0x30]
  0x2806060  ldr        x30, [sp], #0x40
  0x2806064  b          #0x25e0980
  0x2806068  stp        x30, x19, [sp, #-0x10]!
  0x280606c  cbz        x0, #0x280608c
  0x2806070  mov        x19, x0
  0x2806074  bl         #0x2806098   ; -> get_Instance
