## name: mittelwertsatz
## gruppe: 14
## syntax: mittelwertsatz(f,x,a,b)
## kurz: Zwischenstellen x in (a;b) mit f'(x) = (f(b)-f(a))/(b-a)
## param: f | Funktionsterm, z. B. x^3 | x^3
## param: x | Variable | x
## param: a | linke Intervallgrenze | 0
## param: b | rechte Intervallgrenze | 3
## beispiel: mittelwertsatz(x^3,x,0,3)
## hinweis: Dort ist die Tangente parallel zur Sekante durch (a|f(a)) und (b|f(b)). Bogenmaß.
Define LibPub mittelwertsatz(zzf,zzv,zza,zzb)=Func
©mittelwertsatz(f,x,a,b): Stellen in (a;b) mit f' = Sekantensteigung
Local zzmo,zzq,zzp,zzlo,zzhi,zzya,zzyb,zzs,zzm,zzg,zzl,zzk,zzn,zzi,zzj,zzt,zzok
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzq:=approx(zza)
zzp:=approx(zzb)
If getType(zzq)/="NUM" or getType(zzp)/="NUM" Then
Return "Fehler: die Grenzen a und b müssen Zahlen sein"
EndIf
If zzq=zzp Then
Return "Fehler: a und b müssen verschieden sein"
EndIf
zzlo:=zza
zzhi:=zzb
If zzq>zzp Then
zzlo:=zzb
zzhi:=zza
EndIf
zzya:=limit(zzf,zzv,zzlo)
zzyb:=limit(zzf,zzv,zzhi)
zzs:=string(zzya)&string(zzyb)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: f ist an einer Intervallgrenze nicht definiert"
EndIf
zzm:=(zzyb-zzya)/(zzhi-zzlo)
zzg:=limit(derivative(zzf,zzv),zzv,yy1)-zzm
zzq:=approx(zzg)
If getType(zzq)="NUM" Then
zzt:=approx(zzm)
If getType(zzt)/="NUM" Then
zzt:=0
EndIf
If abs(zzq)<=10^(0-10)*(1+abs(zzt)) Then
Return "Jede Stelle zwischen a und b passt: f' = "&string(zzm)&" (f ist linear)"
EndIf
Return "Keine Stelle gefunden – ist f auf [a;b] stetig und differenzierbar? (Sekantensteigung "&string(zzm)&")"
EndIf
zzl:=zeros(zzg,yy1)|yy1>zzlo and yy1<zzhi
zzn:=dim(zzl)
If zzn=0 Then
Return "Keine Stelle gefunden – ist f auf [a;b] stetig und differenzierbar? (Sekantensteigung "&string(zzm)&")"
EndIf
zzk:=approx(zzl)
zzok:=1
For zzi,1,zzn
zzt:=zzk[zzi]
If getType(zzt)/="NUM" Then
zzok:=0
EndIf
EndFor
If zzok=1 Then
For zzi,1,zzn-1
For zzj,1,zzn-zzi
If zzk[zzj]>zzk[zzj+1] Then
zzt:=zzk[zzj]
zzk[zzj]:=zzk[zzj+1]
zzk[zzj+1]:=zzt
zzt:=zzl[zzj]
zzl[zzj]:=zzl[zzj+1]
zzl[zzj+1]:=zzt
EndIf
EndFor
EndFor
EndIf
zzs:=string(zzl)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzl:=approx(zzl)
EndIf
Return zzl
EndFunc
