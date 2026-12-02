## name: prisma
## gruppe: 7
## syntax: prisma(G,uG,h)
## kurz: Prisma: Volumen V=G·h, Mantel M=uG·h, Oberfläche O=2·G+M
## param: G | Inhalt der Grundfläche | 12
## param: uG | Umfang der Grundfläche | 16
## param: h | Höhe des Prismas | 5
## beispiel: prisma(12,16,5)
## hinweis: G und uG der Grundfläche vorher berechnen (z. B. mit den Funktionen zu Kapitel 6)
Define LibPub prisma(zzg,zzug,zzh)=Func
©prisma(G,uG,h): Prisma – Volumen V, Mantel M, Oberfläche O
If approx(zzg)<=0 or approx(zzug)<=0 or approx(zzh)<=0 Then
Return "Fehler: G, uG und h müssen größer als 0 sein"
EndIf
Return ["Volumen V",zzg*zzh;"Mantel M",zzug*zzh;"Oberfläche O",2*zzg+zzug*zzh]
EndFunc
