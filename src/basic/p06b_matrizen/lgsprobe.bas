## name: lgsprobe
## gruppe: 30
## syntax: lgsprobe(A,b,x)
## kurz: Probe: ist x eine Lösung des Gleichungssystems A·x = b?
## param: A | Koeffizientenmatrix, z. B. [2,1;5,3] | [2,1;5,3]
## param: b | rechte Seite als Liste, z. B. {5,13} | {5,13}
## param: x | deine Lösung als Liste, z. B. {2,1} | {2,1}
## beispiel: lgsprobe([2,1;5,3],{5,13},{2,1})
## hinweis: Gerundete Dezimalzahlen gelten nur als richtig, wenn sie korrekt gerundet sind: höchstens eine halbe Einheit der letzten Stelle Abweichung (0.333 für 1/3 ja, 1.9 für 2 nein).
Define LibPub lgsprobe(zza,zzb,zzx)=Func
©lgsprobe(A,b,x): Probe - löst x das Gleichungssystem A·x = b?
Local zzmo,zzd,zzm,zzn,zzu,zzw,zzi,zzj,zzk,zze,zzc,zzq,zzr,zzs,zzt,zzh,zzok,zznum,zzra,zzrb,zzz,zzl,zzv,zzg
If getType(zza)="NUM" Then
Return "Fehler: A muss eine Matrix sein, z. B. [2,1;5,3]"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
Return "Fehler: A muss eine Matrix in eckigen Klammern sein, z. B. [2,1;5,3]"
EndIf
zzm:=zzd[1]
zzn:=zzd[2]
If getType(zzb)="NUM" Then
Return "Fehler: b muss ein Vektor sein, z. B. {5,13}"
EndIf
zzd:=dim(zzb)
If getType(zzd)="NUM" Then
zzu:=zzb
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: b muss ein Vektor sein, z. B. {5,13}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzb[zzi,zzj]
EndFor
EndFor
EndIf
If getType(zzx)="NUM" Then
Return "Fehler: x muss ein Vektor sein, z. B. {2,1}"
EndIf
zzd:=dim(zzx)
If getType(zzd)="NUM" Then
zzw:=zzx
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: x muss ein Vektor sein, z. B. {2,1}"
EndIf
zzw:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzw[zzi+zzj-1]:=zzx[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zzm Then
zzmo:=setMode(5,1)
Return "Fehler: b muss so viele Einträge haben wie A Zeilen hat ("&string(exact(zzm))&")"
EndIf
If dim(zzw)/=zzn Then
zzmo:=setMode(5,1)
Return "Fehler: x muss so viele Einträge haben wie A Spalten hat ("&string(exact(zzn))&")"
EndIf
zzs:=newList(zzm)
zzr:=newList(zzm)
zzh:=newList(zzm)
zzok:=1
zznum:=1
For zzi,1,zzm
zzt:=0
For zzj,1,zzn
zzt:=zzt+zza[zzi,zzj]*zzw[zzj]
EndFor
zzs[zzi]:=zzt
zze:=comDenom(zzt-zzu[zzi])
zzr[zzi]:=zze
If getType(zze)="NUM" Then
If zze/=0 Then
zzok:=0
EndIf
Else
zzok:=0
EndIf
zzq:=approx(zze)
If getType(zzq)="NUM" Then
zzr[zzi]:=zzq
Else
zznum:=0
EndIf
EndFor
If zzok=1 Then
Return "RICHTIG: A·x = b ist erfüllt"
EndIf
If zznum=0 Then
Return "FALSCH: A·x - b = "&string(zzr)&" ist nicht 0"
EndIf
For zzi,1,zzm
zzt:=abs(approx(zzu[zzi]))
For zzj,1,zzn
zzt:=zzt+abs(approx(zza[zzi,zzj]*zzw[zzj]))
EndFor
zzq:=approx(zzt)
If getType(zzq)/="NUM" Then
Return "FALSCH: A·x - b = "&string(zzr)&" ist nicht 0"
EndIf
zzh[zzi]:=zzq
EndFor
zzok:=1
For zzi,1,zzm
If abs(zzr[zzi])>10^(0-10)*zzh[zzi] Then
zzok:=0
EndIf
EndFor
If zzok=1 Then
Return "RICHTIG: A·x = b im Rahmen der Rechengenauigkeit"
EndIf
zze:=zzu[1]
zzc:=[zze]
For zzi,2,zzm
zze:=zzu[zzi]
zzc:=colAugment(zzc,[zze])
EndFor
zzc:=augment(zza,zzc)
For zzi,1,zzm
For zzj,1,zzn+1
zzq:=approx(zzc[zzi,zzj])
If getType(zzq)/="NUM" Then
Return "FALSCH: A·x = "&string(zzs)&", aber b = "&string(zzu)
EndIf
EndFor
EndFor
zzg:=rref(zzc)
zzra:=0
zzrb:=0
For zzi,1,zzm
zzz:=0
For zzj,1,zzn
If zzg[zzi,zzj]/=0 Then
zzz:=1
EndIf
EndFor
If zzz=1 Then
zzra:=zzra+1
zzrb:=zzrb+1
ElseIf zzg[zzi,zzn+1]/=0 Then
zzrb:=zzrb+1
EndIf
EndFor
If zzrb>zzra Then
Return "FALSCH: A·x = "&string(zzs)&", aber b = "&string(zzu)&" (dieses LGS hat überhaupt keine Lösung)"
EndIf
If zzra<zzn Then
zzok:=1
For zzi,1,zzm
zzt:=0
For zzj,1,zzn
zzv:=approx(zzw[zzj])
If getType(zzv)/="NUM" Then
zzq:=0
ElseIf fPart(zzv)=0 Then
zzq:=10^(0-9)*max(1,abs(zzv))
Else
zzk:=0
While zzk<12 and round(zzv,zzk)/=zzv
zzk:=zzk+1
EndWhile
zzq:=0.5*10^(0-zzk)*(1+10^(0-9))
EndIf
zzt:=zzt+abs(approx(zza[zzi,zzj]))*zzq
EndFor
If abs(zzr[zzi])>zzt Then
zzok:=0
EndIf
EndFor
If zzok=1 Then
Return "RICHTIG (gerundet): A·x = "&string(zzs)&", b = "&string(zzu)&" (eine von unendlich vielen Lösungen)"
EndIf
Return "FALSCH: A·x = "&string(zzs)&", aber b = "&string(zzu)&" (das LGS hat unendlich viele Lösungen, Stufenform rref(A|b) = "&string(zzg)&")"
EndIf
zzl:=newList(zzn)
For zzj,1,zzn
zzl[zzj]:=zzg[zzj,zzn+1]
EndFor
zzok:=1
For zzj,1,zzn
zzv:=approx(zzw[zzj])
zzq:=approx(zzl[zzj])
If getType(zzv)/="NUM" Then
zzok:=0
Else
If fPart(zzv)=0 Then
zzt:=10^(0-9)*max(1,abs(zzq))
Else
zzk:=0
While zzk<12 and round(zzv,zzk)/=zzv
zzk:=zzk+1
EndWhile
zzt:=0.5*10^(0-zzk)*(1+10^(0-9))
EndIf
If abs(zzv-zzq)>zzt Then
zzok:=0
EndIf
EndIf
EndFor
If zzok=1 Then
Return "RICHTIG (gerundet): Lösung x = "&string(zzl)
EndIf
Return "FALSCH: A·x = "&string(zzs)&", aber b = "&string(zzu)&"; richtige Lösung x = "&string(zzl)
EndFunc
