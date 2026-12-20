; MetadataInitWorker

; va 0x2647914 file off 0x2643914
  0x2647914  mov        w1, #1
  0x2647918  b          #0x262eb44
  0x264791c  sub        sp, sp, #0xc0
  0x2647920  str        x30, [sp, #0x90]
  0x2647924  stp        x22, x21, [sp, #0xa0]
  0x2647928  stp        x20, x19, [sp, #0xb0]
  0x264792c  adrp       x21, #0x5969000
  0x2647930  add        x21, x21, #0xc98
  0x2647934  mov        x20, x0
  0x2647938  mov        x0, x21
  0x264793c  mov        x19, x1
  0x2647940  bl         #0x260a00c
  0x2647944  add        x8, sp, #0x48
  0x2647948  add        x0, x21, #8
  0x264794c  bl         #0x25e4d64
  0x2647950  adrp       x21, #0x5969000
  0x2647954  add        x21, x21, #0xca0
  0x2647958  mov        w22, #0x18
  0x264795c  ldp        x8, x9, [x21, #0x40]
  0x2647960  mov        x0, sp
  0x2647964  str        xzr, [sp, #0x40]
  0x2647968  stp        x21, x8, [sp]
  0x264796c  stp        x9, x9, [sp, #0x10]
  0x2647970  stp        xzr, x8, [sp, #0x20]
  0x2647974  stp        x9, x9, [sp, #0x30]
  0x2647978  bl         #0x25e4c70
  0x264797c  ldr        x8, [sp, #0x50]
  0x2647980  ldr        x9, [sp, #8]
  0x2647984  cmp        x8, x9
  0x2647988  b.ne       #0x26479ac
  0x264798c  ldr        x8, [sp, #0x58]
  0x2647990  ldr        x9, [sp, #0x10]
  0x2647994  cmp        x8, x9
  0x2647998  b.ne       #0x26479ac
  0x264799c  ldr        x9, [sp, #0x60]
  0x26479a0  ldr        x10, [sp, #0x18]
  0x26479a4  cmp        x9, x10
  0x26479a8  b.eq       #0x2647a18
  0x26479ac  ldr        x8, [sp, #0x68]
  0x26479b0  ldr        x0, [x8, #0x10]
  0x26479b4  mov        x1, x19
  0x26479b8  blr        x20
  0x26479bc  ldp        x9, x10, [sp, #0x60]
  0x26479c0  ldrh       w8, [x9, #8]
  0x26479c4  ldr        x11, [x9]
  0x26479c8  add        x10, x10, #0x18
  0x26479cc  str        x10, [sp, #0x68]
  0x26479d0  nop        
  0x26479d4  umaddl     x8, w8, w22, x11
  0x26479d8  cmp        x10, x8
  0x26479dc  b.ne       #0x2647a0c
  0x26479e0  ldr        x8, [sp, #0x58]
  0x26479e4  add        x9, x9, #0x10
  0x26479e8  cmp        x9, x8
  0x26479ec  b.eq       #0x2647a08
  0x26479f0  ldr        x10, [x9]
  0x26479f4  ldrh       w11, [x9, #8]
  0x26479f8  add        x9, x9, #0x10
  0x26479fc  str        x10, [sp, #0x68]
  0x2647a00  cbz        w11, #0x26479e8
  0x2647a04  sub        x8, x9, #0x10
  0x2647a08  str        x8, [sp, #0x60]
  0x2647a0c  add        x0, sp, #0x48
  0x2647a10  bl         #0x25e4c70
  0x2647a14  b          #0x264795c
  0x2647a18  cmp        x9, x8
  0x2647a1c  b.eq       #0x2647a30
  0x2647a20  ldr        x8, [sp, #0x68]
  0x2647a24  ldr        x9, [sp, #0x20]
  0x2647a28  cmp        x8, x9
  0x2647a2c  b.ne       #0x26479b0
  0x2647a30  adrp       x0, #0x5969000
  0x2647a34  add        x0, x0, #0xc98
  0x2647a38  bl         #0x260a014
  0x2647a3c  ldp        x20, x19, [sp, #0xb0]
  0x2647a40  ldr        x30, [sp, #0x90]
  0x2647a44  ldp        x22, x21, [sp, #0xa0]
  0x2647a48  add        sp, sp, #0xc0
  0x2647a4c  ret        
