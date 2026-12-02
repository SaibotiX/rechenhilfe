## name: zinsumrechnung
## gruppe: 21
## syntax: zinsumrechnung(i,m,im)
## kurz: Äquivalente Zinssätze im=(1+i)^(1/m)−1, i=(1+im)^m−1 – eine als x
## param: i | effektiver Jahreszinssatz (0.04 = 4 %) | 0.04
## param: m | Zinsperioden pro Jahr (12 = monatlich, 4 = quartalsweise) | 12
## param: im | unterjähriger (äquivalenter) Zinssatz pro Periode | x
## beispiel: zinsumrechnung(0.04,12,x)
## hinweis: Konformer (äquivalenter) Zinssatz. Bankkonvention (relativer Zinssatz i/m): nominalzins
Define LibPub zinsumrechnung(zzi,zzm,zzim)=Func
©zinsumrechnung(i,m,im): äquivalente Zinssätze i und im – gesucht = x
Local zzmo,zza,zzb
zzmo:=setMode(5,2)
If string(zzm)="x" Then
Return "Fehler: m (Zinsperioden pro Jahr) muss eine Zahl sein, nicht x"
EndIf
If zzm<=0 Then
Return "Fehler: m muss eine positive ganze Zahl sein (z. B. 12 oder 4)"
EndIf
If fPart(zzm)/=0 Then
Return "Fehler: m muss eine positive ganze Zahl sein (z. B. 12 oder 4)"
EndIf
If string(zzi)="x" Then
If string(zzim)="x" Then
Return "Fehler: genau eine der Größen i und im muss x sein (x darf keinen Wert haben)"
EndIf
If zzim<=0-1 Then
Return "Fehler: im muss größer als −1 sein (Zinssatz als Dezimalzahl)"
EndIf
zza:=(1+zzim)^zzm-1
zzb:=zzim
ElseIf string(zzim)="x" Then
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 4 % = 0.04)"
EndIf
zza:=zzi
zzb:=(1+zzi)^(1/zzm)-1
Else
Return "Fehler: genau eine der Größen i und im muss x sein (x darf keinen Wert haben)"
EndIf
Return ["i",zza;"m",zzm;"im",zzb]
EndFunc
