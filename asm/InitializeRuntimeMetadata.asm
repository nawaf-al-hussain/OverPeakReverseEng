; InitializeRuntimeMetadata

; va 0x25e09d4 file off 0x25dc9d4
  0x25e09d4  str        x30, [sp, #-0x10]!
  0x25e09d8  bl         #0x2647914
  0x25e09dc  dmb        ish
  0x25e09e0  ldr        x30, [sp], #0x10
  0x25e09e4  ret        
  0x25e09e8  b          #0x2647914
  0x25e09ec  ldr        w0, [x0, #0x114]
  0x25e09f0  b          #0x2630da0
  0x25e09f4  ret        
