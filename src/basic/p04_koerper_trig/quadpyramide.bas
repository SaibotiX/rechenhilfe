## name: quadpyramide
## gruppe: 7
## syntax: quadpyramide(a,h)
## kurz: Quadratische Pyramide aus Grundkante a und Höhe h: V, M, O
## param: a | Grundkante (Seite des Quadrats) | 6
## param: h | Höhe der Pyramide | 4
## beispiel: quadpyramide(6,4)
## hinweis: Seitenhöhe ha = Höhe eines Seitendreiecks; Seitenkante s = Kante von der Ecke zur Spitze
Define LibPub quadpyramide(zza,zzh)=Func
©quadpyramide(a,h): quadratische Pyramide, Grundkante a, Höhe h
Local zzhs,zzm
If approx(zza)<=0 or approx(zzh)<=0 Then
Return "Fehler: a und h müssen größer als 0 sein"
EndIf
zzhs:=sqrt(zzh^2+zza^2/4)
zzm:=2*zza*zzhs
Return ["Grundfläche G",zza^2;"Volumen V",zza^2*zzh/3;"Seitenhöhe ha",zzhs;"Mantel M",zzm;"Oberfläche O",zza^2+zzm;"Seitenkante s",sqrt(zzh^2+zza^2/2)]
EndFunc
