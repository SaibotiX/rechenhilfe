## name: iststammfkt
## gruppe: 30
## syntax: iststammfkt(f,x,F)
## kurz: Prüft deine Stammfunktion F von f (Probe F' = f): RICHTIG / FALSCH
## param: f | Funktionsterm (Integrand), z. B. 2*sin(3*x)+exp(-x) | 2*sin(3*x)+exp(-x)
## param: x | Variable | x
## param: F | deine Stammfunktion (ohne oder mit +C) | -2/3*cos(3*x)-exp(-x)
## beispiel: iststammfkt(2*sin(3*x)+exp(-x),x,-2/3*cos(3*x)-exp(-x))
## hinweis: Stammfunktionen dürfen sich um eine Konstante unterscheiden – geprüft wird F' = f. Bogenmaß.
Define LibPub iststammfkt(zzf,zzv,zzmein)=Func
©iststammfkt(f,x,F): prüft deine Stammfunktion F von f (F' = f?)
Local zzmo,zzq,zzd,zzds,zzdi,zzs,zzt,zzi,zzp,zzl,zza,zzb,zzn,zzu,zzst
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzd:=derivative(zzmein,zzv)
zzds:=string(zzd)
zzdi:=zzd-zzf
zzs:=string(zzdi)
If zzs="0" or zzs="0." Then
Return "RICHTIG: F' = f, also ist F eine Stammfunktion"
EndIf
zzs:=string(expand(zzdi))
If zzs="0" or zzs="0." Then
Return "RICHTIG: F' = f, also ist F eine Stammfunktion"
EndIf
zzs:=string(comDenom(zzdi))
If zzs="0" or zzs="0." Then
Return "RICHTIG: F' = f, also ist F eine Stammfunktion"
EndIf
zzs:=string(tExpand(zzdi))
If zzs="0" or zzs="0." Then
Return "RICHTIG: F' = f, also ist F eine Stammfunktion"
EndIf
zzmo:=setMode(4,2)
zzt:={0.3127,0.8713,1.3419,2.1931,2.9173,4.1377,0-0.6421,0-1.5313}
zzn:=0
zzu:=0
For zzi,1,8
zzp:=zzt[zzi]
zzl:=seq(zzd,zzv,zzp,zzp)
zza:=approx(zzl[1])
zzl:=seq(zzf,zzv,zzp,zzp)
zzb:=approx(zzl[1])
If getType(zza)="NUM" and getType(zzb)="NUM" Then
If abs(zza-zzb)<=10^(0-9)*(abs(zza)+abs(zzb))+10^(0-12) Then
zzn:=zzn+1
Else
zzu:=zzu+1
EndIf
EndIf
EndFor
If zzu=0 and zzn>=2 Then
Return "RICHTIG: F' = f (Zahlenprobe), also ist F eine Stammfunktion"
EndIf
zzmo:=setMode(4,1)
zzst:=string(integral(zzf,zzv))
If zzu>0 Then
Return "FALSCH: F' = "&(zzds)&" ist nicht f. Eine Stammfunktion ist "&(zzst)
EndIf
Return "UNKLAR: nicht entscheidbar (weitere Variablen?) – F' = "&(zzds)&", eine Stammfunktion ist "&(zzst)
EndFunc
