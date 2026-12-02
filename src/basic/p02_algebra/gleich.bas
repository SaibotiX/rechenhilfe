## name: gleich
## gruppe: 30
## syntax: gleich(a,b)
## kurz: Prüft, ob zwei Terme oder Zahlen gleichwertig sind
## param: a | Erster Term, z. B. dein Ergebnis | (a+b)^2
## param: b | Zweiter Term zum Vergleich | a^2+2*a*b+b^2
## beispiel: gleich((a+b)^2,a^2+2*a*b+b^2)
## hinweis: Erst exakter Vergleich, sonst Zahlenprobe mit positiven Werten für a bis z. Exakte Zahlen ohne Toleranz, Dezimalzahlen auf 9 Stellen.
Define LibPub gleich(zza,zzb)=Func
©gleich(a,b): prüft, ob zwei Terme oder Zahlen gleichwertig sind
Local zzmo,zzfa,zzfb,zzd,zzs,zzwm,zzva,zzvb,zzl,zzj,zzk,zzw,zzn,zzu,zzt,zzp,zzq
zzfa:=zza
zzfb:=zzb
zzs:=string(zzfa)&" "&string(zzfb)
If inString(zzs,"=")>0 or inString(zzs,"{")>0 or inString(zzs,"[")>0 Then
Return "Fehler: bitte zwei Terme eingeben (keine Gleichung, Liste oder Matrix)"
EndIf
zzd:=zzfa-zzfb
zzs:=string(zzd)
If zzs="0" or zzs="0." Then
Return "RICHTIG: gleichwertig"
EndIf
zzwm:=""
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
If getMode(2)=1 Then
zzwm:=" (Winkel im Bogenmaß)"
ElseIf getMode(2)=2 Then
zzwm:=" (Winkel in Grad)"
Else
zzwm:=" (Winkel in Gon)"
EndIf
EndIf
zzs:=string(expand(zzd))
If zzs="0" or zzs="0." Then
Return "RICHTIG: gleichwertig"
EndIf
zzs:=string(comDenom(zzd))
If zzs="0" or zzs="0." Then
Return "RICHTIG: gleichwertig"
EndIf
zzmo:=setMode(5,1)
zzmo:=setMode(4,2)
zzmo:=setMode(1,7)
zzva:=approx(zzfa)
zzvb:=approx(zzfb)
zzt:=approx(abs(zzd))
If getType(zzt)="NUM" Then
If getType(zzd)="NUM" Then
If inString(string(zzd),".")=0 Then
Return "FALSCH: nicht gleich, Differenz a-b = "&string(zzd)&(zzwm)
EndIf
EndIf
If getType(zzva)="NUM" and getType(zzvb)="NUM" Then
If abs(zzva)<10^12 and abs(zzvb)<10^12 Then
If fPart(zzva)=0 and fPart(zzvb)=0 and zzva/=zzvb Then
Return "FALSCH: nicht gleich, Differenz a-b = "&string(approx(zzd))&(zzwm)
EndIf
EndIf
If zzt<=10^(0-9)*(abs(zzva)+abs(zzvb)) Then
Return "RICHTIG: gleich (Zahlenwerte stimmen auf 9 Stellen überein)"&(zzwm)
EndIf
EndIf
If zzt<=10^(0-11) Then
Return "UNKLAR: Unterschied kleiner als 10^-11 (Rundungsfehler möglich)"
EndIf
Return "FALSCH: nicht gleich, Differenz a-b = "&string(approx(zzd))&(zzwm)
EndIf
zzn:=0
zzu:=0
For zzj,1,4
zzva:=zzfa
zzvb:=zzfb
If zzj=4 Then
zzva:=approx(zzfa)
zzvb:=approx(zzfb)
EndIf
zzp:=approx(zzva)
zzq:=approx(zzvb)
zzk:=1
While zzk<=26
If getType(zzp)="NUM" and getType(zzq)="NUM" Then
zzk:=27
Else
zzs:=char(97+mod(zzk+22,26))
If expr("getType("&(zzs)&")")="NONE" Then
zzb:=expr(zzs)
If zzj=1 Then
zzw:=1+mod(zzk,3)+zzk/29
ElseIf zzj=2 Then
zzw:=1/2+mod(5*zzk,7)/3+zzk/31
ElseIf zzj=3 Then
zzw:=3/2+mod(3*zzk,5)/4+zzk/37
Else
zzw:=2+mod(zzk,3)
EndIf
zzl:=seq(zzva,zzb,zzw,zzw)
zzva:=zzl[1]
zzl:=seq(zzvb,zzb,zzw,zzw)
zzvb:=zzl[1]
zzp:=approx(zzva)
zzq:=approx(zzvb)
EndIf
zzk:=zzk+1
EndIf
EndWhile
If getType(zzp)="NUM" and getType(zzq)="NUM" Then
zzt:=zzva-zzvb
If zzj=4 Then
If abs(zzp)<10^12 and abs(zzq)<10^12 Then
If fPart(zzp)=0 and fPart(zzq)=0 and zzp/=zzq Then
Return "FALSCH: nicht gleich"&(zzwm)
EndIf
EndIf
ElseIf getType(zzt)="NUM" and inString(string(zzt),".")=0 Then
If zzt/=0 Then
Return "FALSCH: nicht gleich"&(zzwm)
EndIf
zzn:=zzn+1
Else
zzn:=zzn+1
zzt:=abs(zzp-zzq)
If zzt>10^(0-9)*(abs(zzp)+abs(zzq)) Then
If zzt>10^(0-11) Then
Return "FALSCH: nicht gleich"&(zzwm)
EndIf
zzu:=1
EndIf
EndIf
EndIf
EndFor
If zzn=0 Then
Return "UNKLAR: Zahlenprobe nicht möglich (nur Variablen a bis z, reelle Werte)"
EndIf
If zzu=1 Then
Return "UNKLAR: Unterschied kleiner als 10^-11 (Rundungsfehler möglich)"
EndIf
Return "RICHTIG: bei Zahlenprobe mit positiven Werten gleich"&(zzwm)
EndFunc
