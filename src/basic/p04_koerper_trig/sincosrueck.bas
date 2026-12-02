## name: sincosrueck
## gruppe: 26
## syntax: sincosrueck(A,ω,φ0)
## kurz: A·sin(ω·(x+φ0)) umformen in C1·sin(ω·x)+C2·cos(ω·x)
## param: A | Amplitude | 2
## param: ω | Kreisfrequenz | 3
## param: φ0 | Nullphasenwinkel (Bogenmaß) | pi/6
## beispiel: sincosrueck(2,3,pi/6)
## hinweis: C1 = A·cos(ω·φ0), C2 = A·sin(ω·φ0); Winkel im Bogenmaß
Define LibPub sincosrueck(zzam,zzom,zzp0)=Func
©sincosrueck(A,ω,φ0): A·sin(ω·(x+φ0)) als C1·sin(ω·x)+C2·cos(ω·x)
Local zzmo,zzw,zzq,zzex,zzc1,zzc2
zzmo:=setMode(2,1)
zzw:=zzom*zzp0
zzq:=zzw*12/pi
zzex:=0
If getType(zzq)="NUM" Then
If mod(zzq,2)=0 or mod(zzq,3)=0 Then
zzex:=1
EndIf
EndIf
If zzex=1 Then
zzw:=mod(zzq,24)*pi/12
zzc1:=zzam*cos(zzw)
zzc2:=zzam*sin(zzw)
Else
zzc1:=approx(zzam*cos(zzw))
zzc2:=approx(zzam*sin(zzw))
EndIf
Return ["C1",zzc1;"C2",zzc2]
EndFunc
