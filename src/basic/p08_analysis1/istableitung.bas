## name: istableitung
## gruppe: 30
## syntax: istableitung(f,x,f1)
## kurz: Prüft deine Ableitung f1 von f: RICHTIG / FALSCH (+ richtige f')
## param: f | Funktionsterm, z. B. x^2*sin(x) | x^2*sin(x)
## param: x | Variable | x
## param: f1 | deine Ableitung (von Hand gerechnet) | 2*x*sin(x)+x^2*cos(x)
## beispiel: istableitung(x^2*sin(x),x,2*x*sin(x)+x^2*cos(x))
## hinweis: Erst exakter Vergleich, sonst Zahlenprobe an 8 Stellen. Winkelfunktionen im Bogenmaß.
Define LibPub istableitung(zzf,zzv,zzmein)=Func
©istableitung(f,x,f1): prüft deine Ableitung f1 von f (Bogenmaß)
Local zzmo,zzq,zzd,zzds,zzdi,zzs,zzt,zzi,zzp,zzl,zza,zzb,zzn,zzu
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzd:=derivative(zzf,zzv)
zzds:=string(zzd)
zzdi:=zzd-zzmein
zzs:=string(zzdi)
If zzs="0" or zzs="0." Then
Return "RICHTIG: f' = "&(zzds)
EndIf
zzs:=string(expand(zzdi))
If zzs="0" or zzs="0." Then
Return "RICHTIG: f' = "&(zzds)
EndIf
zzs:=string(comDenom(zzdi))
If zzs="0" or zzs="0." Then
Return "RICHTIG: f' = "&(zzds)
EndIf
zzs:=string(tExpand(zzdi))
If zzs="0" or zzs="0." Then
Return "RICHTIG: f' = "&(zzds)
EndIf
zzmo:=setMode(4,2)
zzt:={0.3127,0.8713,1.3419,2.1931,2.9173,4.1377,0-0.6421,0-1.5313}
zzn:=0
zzu:=0
For zzi,1,8
zzp:=zzt[zzi]
zzl:=seq(zzd,zzv,zzp,zzp)
zza:=approx(zzl[1])
zzl:=seq(zzmein,zzv,zzp,zzp)
zzb:=approx(zzl[1])
If getType(zza)="NUM" and getType(zzb)="NUM" Then
If abs(zza-zzb)<=10^(0-9)*(abs(zza)+abs(zzb))+10^(0-12) Then
zzn:=zzn+1
Else
zzu:=zzu+1
EndIf
EndIf
EndFor
If zzu>0 Then
Return "FALSCH: richtig ist f' = "&(zzds)
EndIf
If zzn>=2 Then
Return "RICHTIG: stimmt mit f' = "&(zzds)&" überein (Zahlenprobe)"
EndIf
Return "UNKLAR: nicht entscheidbar (weitere Variablen?) – richtig ist f' = "&(zzds)
EndFunc
