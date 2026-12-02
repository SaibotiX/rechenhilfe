## name: lgs
## gruppe: 12
## syntax: lgs(A,b)
## kurz: Löst das lineare Gleichungssystem A·x = b (Lösung als Liste)
## param: A | Koeffizientenmatrix, z. B. [2,1,-1;-3,-1,2;-2,1,2] | [2,1,-1;-3,-1,2;-2,1,2]
## param: b | rechte Seite als Liste, z. B. {8,-11,-3} | {8,-11,-3}
## beispiel: lgs([2,1,-1;-3,-1,2;-2,1,2],{8,-11,-3})
## hinweis: Ergebnis {x1,x2,…} bei genau einer Lösung, sonst ein Text: keine Lösung oder unendlich viele Lösungen (mit Stufenform rref).
Define LibPub lgs(zza,zzb)=Func
©lgs(A,b): löst A·x = b; eindeutige Lösung als Liste {x1,x2,...}
Local zzmo,zzd,zzm,zzn,zzu,zzi,zzj,zze,zzc,zzq,zzr,zzra,zzrb,zzz,zzx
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
If dim(zzu)/=zzm Then
zzmo:=setMode(5,1)
Return "Fehler: b muss so viele Einträge haben wie A Zeilen hat ("&string(exact(zzm))&")"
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
Return "Fehler: A und b dürfen nur Zahlen enthalten (bei Parametern rref(augment(A,b)) verwenden)"
EndIf
EndFor
EndFor
zzr:=rref(zzc)
zzra:=0
zzrb:=0
For zzi,1,zzm
zzz:=0
For zzj,1,zzn
If zzr[zzi,zzj]/=0 Then
zzz:=1
EndIf
EndFor
If zzz=1 Then
zzra:=zzra+1
zzrb:=zzrb+1
ElseIf zzr[zzi,zzn+1]/=0 Then
zzrb:=zzrb+1
EndIf
EndFor
If zzrb>zzra Then
Return "keine Lösung: die Gleichungen widersprechen sich; Stufenform rref(A|b) = "&string(zzr)
EndIf
If zzra<zzn Then
zzmo:=setMode(5,1)
Return "unendlich viele Lösungen: "&string(exact(zzn-zzra))&" Unbekannte frei wählbar; Stufenform rref(A|b) = "&string(zzr)
EndIf
zzx:=newList(zzn)
For zzi,1,zzn
zzx[zzi]:=zzr[zzi,zzn+1]
EndFor
Return zzx
EndFunc
