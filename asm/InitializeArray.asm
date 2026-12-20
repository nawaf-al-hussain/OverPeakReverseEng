; InitializeArray

; va 0x43bf3d4 file off 0x43bb3d4
  0x43bf3d4  cbz        x0, #0x43bf3e0
  0x43bf3d8  cbz        x1, #0x43bf3e0
  0x43bf3dc  b          #0x25ec500
  0x43bf3e0  stp        x30, x19, [sp, #-0x10]!
  0x43bf3e4  adrp       x0, #0x561f000
  0x43bf3e8  ldr        x0, [x0, #0x648]
  0x43bf3ec  bl         #0x25e09e8
  0x43bf3f0  bl         #0x25e0c6c
  0x43bf3f4  mov        x1, xzr
  0x43bf3f8  mov        x19, x0
  0x43bf3fc  bl         #0x4408f10
  0x43bf400  adrp       x0, #0x5634000
  0x43bf404  ldr        x0, [x0, #0xc8]
  0x43bf408  bl         #0x25e09e8
  0x43bf40c  mov        x1, x0
  0x43bf410  mov        x0, x19
  0x43bf414  bl         #0x25e0b40
  0x43bf418  mov        x1, xzr
  0x43bf41c  b          #0x44dab34   ; -> InternalGetHashCode
  0x43bf420  b          #0x25ec5d4
  0x43bf424  b          #0x25ec5ec
  0x43bf428  cbz        x0, #0x43bf430
  0x43bf42c  b          #0x25ec5ec
  0x43bf430  str        x30, [sp, #-0x20]!
  0x43bf434  stp        x20, x19, [sp, #0x10]
  0x43bf438  adrp       x0, #0x561d000
  0x43bf43c  ldr        x0, [x0, #0xf88]
  0x43bf440  bl         #0x25e09e8
  0x43bf444  bl         #0x25e0c6c
  0x43bf448  mov        x19, x0
  0x43bf44c  adrp       x0, #0x5633000
  0x43bf450  ldr        x0, [x0, #0xd90]
  0x43bf454  bl         #0x25e09e8
  0x43bf458  mov        x20, x0
  0x43bf45c  adrp       x0, #0x5625000
  0x43bf460  ldr        x0, [x0, #0x4a8]
  0x43bf464  bl         #0x25e09e8
  0x43bf468  mov        x2, x0
  0x43bf46c  mov        x0, x19
  0x43bf470  mov        x1, x20
  0x43bf474  mov        x3, xzr
  0x43bf478  bl         #0x4401028
  0x43bf47c  adrp       x0, #0x5634000
  0x43bf480  ldr        x0, [x0, #0xd0]
  0x43bf484  bl         #0x25e09e8
  0x43bf488  mov        x1, x0
  0x43bf48c  mov        x0, x19
  0x43bf490  bl         #0x25e0b40
  0x43bf494  b          #0x25ec618
  0x43bf498  stp        x30, x19, [sp, #-0x10]!
  0x43bf49c  bl         #0x25ec618
  0x43bf4a0  tbz        w0, #0, #0x43bf4ac
  0x43bf4a4  ldp        x30, x19, [sp], #0x10
  0x43bf4a8  ret        
