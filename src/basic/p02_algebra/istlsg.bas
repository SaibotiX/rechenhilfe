## name: istlsg
## gruppe: 30
## syntax: istlsg(gl,v,w)
## kurz: Probe: erfüllt der Wert w für die Variable v die Gleichung gl?
## param: gl | Gleichung, z. B. x^2-5*x+6=0 | x^2-5*x+6=0
## param: v | Variable der Gleichung | x
## param: w | Wert, der geprüft wird (deine Lösung) | 3
## beispiel: istlsg(x^2-5*x+6=0,x,3)
## hinweis: Eine Dezimalzahl gilt als richtig gerundet, wenn eine Lösung um höchstens eine halbe Einheit der letzten Stelle abweicht.
Define LibPub istlsg(zzgl,zzv,zzw)=Func
©istlsg(gl,v,w): Probe - erfüllt v=w die Gleichung gl?
Local zzmo,zzs,zzt,zzwm,zzl,zzr,zzwn,zzg,zzvl,zzvr,zzna,zznb,zzd,zzq,zzh,zzj,zzk,zzga,zzgb,zzgc,zzz,zzm,zzp
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: v muss eine Variable ohne gespeicherten Wert sein, z. B. x"
EndIf
zzs:=string(zzgl)
If zzs="true" Then
Return "RICHTIG: die Gleichung ist für jeden Wert erfüllt"
EndIf
If zzs="false" Then
Return "FALSCH: die Gleichung ist für keinen Wert erfüllt"
EndIf
If inString(zzs,"=")=0 Then
Return "Fehler: gl muss eine Gleichung sein, z. B. x^2-5*x+6=0"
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
zzmo:=setMode(5,1)
zzmo:=setMode(4,2)
zzmo:=setMode(1,7)
zzl:=left(zzgl)
zzr:=right(zzgl)
zzwn:=approx(zzw)
If getType(zzwn)="NUM" Then
zzg:=seq(zzl,zzv,zzw,zzw)
zzvl:=zzg[1]
zzg:=seq(zzr,zzv,zzw,zzw)
zzvr:=zzg[1]
Else
zzq:=approx(abs(zzw))
If getType(zzq)="NUM" Then
zzvl:=expr("("&string(zzl)&")|"&string(zzv)&"=("&string(zzw)&")")
zzvr:=expr("("&string(zzr)&")|"&string(zzv)&"=("&string(zzw)&")")
zzna:=approx(abs(zzvl))
zznb:=approx(abs(zzvr))
zzq:=approx(abs(zzvl-zzvr))
If getType(zzna)="NUM" and getType(zznb)="NUM" and getType(zzq)="NUM" Then
zzs:=string(zzvl)
zzt:=string(zzvr)
zzd:=string(expand(zzvl-zzvr))
If zzd="0" or zzd="0." or zzq<=10^(0-12)*(zzna+zznb) Then
Return "RICHTIG: links = rechts = "&(zzs)&(zzwm)
EndIf
Return "FALSCH: links = "&(zzs)&", rechts = "&(zzt)&(zzwm)
EndIf
Return "Fehler: w muss eine Zahl oder ein Term sein"
EndIf
zzvl:=limit(zzl,zzv,zzw)
zzvr:=limit(zzr,zzv,zzw)
EndIf
zzs:=string(zzvl)
zzt:=string(zzvr)
If zzs="undef" or zzt="undef" Then
Return "FALSCH: für "&string(zzv)&" = "&string(zzw)&" nicht definiert (z. B. Division durch 0)"
EndIf
zzna:=approx(zzvl)
zznb:=approx(zzvr)
If getType(zzna)="NUM" and getType(zznb)="NUM" Then
zzd:=zzvl-zzvr
zzq:=string(expand(zzd))
If zzq="0" or zzq="0." Then
Return "RICHTIG: links = rechts = "&(zzs)&(zzwm)
EndIf
If fPart(zzwn)=0 and fPart(zzna)=0 and fPart(zznb)=0 and abs(zzna)<10^14 and abs(zznb)<10^14 Then
Return "FALSCH: links = "&(zzs)&", rechts = "&(zzt)&(zzwm)
EndIf
If abs(zzna-zznb)<=10^(0-12)*(abs(zzna)+abs(zznb)) Then
Return "RICHTIG: links = rechts = "&(zzs)&(zzwm)
EndIf
If getType(zzvl)/="NUM" Then
zzs:=string(zzna)
EndIf
If getType(zzvr)/="NUM" Then
zzt:=string(zznb)
EndIf
If zzwn/=0 Then
For zzj,1,2
zzh:=10^(0-9)*abs(zzwn)
If zzj=2 Then
zzk:=1
While zzk<12 and round(zzwn,zzk)/=zzwn
zzk:=zzk+1
EndWhile
zzh:=0.5*min(approx(10^(0-zzk)),0.05*abs(zzwn))
EndIf
If zzj=1 or fPart(zzwn)/=0 Then
zzg:=seq(zzl-zzr,zzv,zzwn-zzh,zzwn+1.5*zzh,zzh)
zzga:=approx(zzg[1])
zzgb:=zzna-zznb
zzgc:=approx(zzg[3])
If getType(zzga)="NUM" and getType(zzgc)="NUM" Then
If zzga*zzgc<0 and (zzgb-zzga)*(zzgc-zzgb)>=0 Then
If zzj=1 Then
Return "RICHTIG: links = rechts im Rahmen der Rechengenauigkeit"&(zzwm)
EndIf
Return "RICHTIG (gerundet): links = "&(zzs)&", rechts = "&(zzt)&(zzwm)
EndIf
EndIf
EndIf
EndFor
If zzwm="" Then
zzz:=zeros(zzl-zzr,zzv)
zzk:=1
While zzk<12 and round(zzwn,zzk)/=zzwn
zzk:=zzk+1
EndWhile
For zzj,1,2
zzh:=0.5*10^(0-9)*abs(zzwn)
If zzj=2 Then
zzh:=0.5*min(approx(10^(0-zzk)),0.05*abs(zzwn))
EndIf
If zzj=1 or fPart(zzwn)/=0 Then
For zzm,1,dim(zzz)
zzp:=approx(zzz[zzm])
If getType(zzp)="NUM" Then
If abs(zzp-zzwn)<=zzh Then
If zzj=1 Then
Return "RICHTIG: links = rechts im Rahmen der Rechengenauigkeit"
EndIf
Return "RICHTIG (gerundet): links = "&(zzs)&", rechts = "&(zzt)
EndIf
EndIf
EndFor
EndIf
EndFor
EndIf
EndIf
Return "FALSCH: links = "&(zzs)&", rechts = "&(zzt)&(zzwm)
EndIf
zzq:=approx(abs(zzvl)+abs(zzvr))
If getType(zzq)="NUM" Then
Return "FALSCH: für "&string(zzv)&" = "&string(zzw)&" nicht reell (Wurzel oder Logarithmus nicht definiert)"
EndIf
zzq:=approx(1/zzq)
If getType(zzq)="NUM" Then
Return "FALSCH: für "&string(zzv)&" = "&string(zzw)&" nicht definiert (z. B. Division durch 0)"
EndIf
zzd:=zzvl-zzvr
zzq:=string(expand(zzd))
If zzq="0" or zzq="0." Then
Return "RICHTIG: links = rechts = "&(zzs)&(zzwm)
EndIf
zzq:=string(comDenom(zzd))
If zzq="0" or zzq="0." Then
Return "RICHTIG: links = rechts = "&(zzs)&(zzwm)
EndIf
For zzj,1,3
zzna:=zzvl
zznb:=zzvr
zzk:=1
While zzk<=26
zzga:=approx(zzna)
zzgb:=approx(zznb)
If getType(zzga)="NUM" and getType(zzgb)="NUM" Then
zzk:=27
Else
zzm:=char(97+mod(zzk+22,26))
If expr("getType("&(zzm)&")")="NONE" Then
zzw:=expr(zzm)
zzh:=1/2+mod(zzj*zzk,7)/3+zzk/(29+2*zzj)
zzg:=seq(zzna,zzw,zzh,zzh)
zzna:=zzg[1]
zzg:=seq(zznb,zzw,zzh,zzh)
zznb:=zzg[1]
EndIf
zzk:=zzk+1
EndIf
EndWhile
zzga:=approx(zzna)
zzgb:=approx(zznb)
If getType(zzga)="NUM" and getType(zzgb)="NUM" Then
If abs(zzga-zzgb)>10^(0-9)*(abs(zzga)+abs(zzgb)) and abs(zzga-zzgb)>10^(0-11) Then
Return "FALSCH: links = "&(zzs)&", rechts = "&(zzt)&" (nicht für alle Werte der übrigen Variablen)"&(zzwm)
EndIf
EndIf
EndFor
Return "UNKLAR: links = "&(zzs)&", rechts = "&(zzt)&" (nicht entscheidbar, weitere Variablen)"&(zzwm)
EndFunc
