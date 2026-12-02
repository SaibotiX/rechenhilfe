## name: grenzwert
## gruppe: 14
## syntax: grenzwert(f,x,a)
## kurz: Grenzwert von f für x gegen a (auch a = infinity oder -infinity)
## param: f | Funktionsterm, z. B. (x^2-1)/(x-1) | (x^2-1)/(x-1)
## param: x | Variable | x
## param: a | Stelle, gegen die x geht (unendlich: infinity eingeben) | 1
## beispiel: grenzwert((x^2-1)/(x-1),x,1)
## hinweis: Existiert kein Grenzwert, werden der links- und der rechtsseitige Grenzwert angezeigt. Bogenmaß.
Define LibPub grenzwert(zzf,zzv,zza)=Func
©grenzwert(f,x,a): Grenzwert von f für x gegen a (a darf ∞ sein)
Local zzmo,zzq,zzr,zzl,zzrr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzr:=limit(zzf,zzv,zza)
If string(zzr)="undef" Then
If inString(string(zza),"∞")=0 Then
zzl:=limit(zzf,zzv,zza,0-1)
zzrr:=limit(zzf,zzv,zza,1)
Return "Kein Grenzwert für "&string(zzv)&" gegen "&string(zza)&": von links "&string(zzl)&", von rechts "&string(zzrr)
EndIf
Return "Kein Grenzwert für "&string(zzv)&" gegen "&string(zza)&" (f nähert sich keiner Zahl)"
EndIf
zzs:=string(zzr)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
