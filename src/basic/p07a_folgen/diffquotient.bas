## name: diffquotient
## gruppe: 14
## syntax: diffquotient(f,x,a,b)
## kurz: Differenzenquotient (mittlere Änderungsrate) (f(b)-f(a))/(b-a)
## param: f | Funktionsterm, z. B. x^2-x-1 | x^2-x-1
## param: x | Variable von f | x
## param: a | Stelle a (bzw. x0) | 1
## param: b | Stelle b (bzw. x1, auch x0+h mit Symbol h) | 3
## beispiel: diffquotient(x^2-x-1,x,1,3)
## hinweis: Mit b = a+h (h Symbol) erhält man den Term, dessen Grenzwert für h → 0 die Ableitung f'(a) ist. Rechnet im Bogenmaß
Define LibPub diffquotient(zzf,zzv,zza,zzb)=Func
©diffquotient(f,x,a,b): (f(b)-f(a))/(b-a), mittlere Änderungsrate
Local zzmo,zzfa,zzfb,zzt
zzmo:=setMode(2,1)
zzt:=approx(zzb-zza)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: a und b müssen verschieden sein (Division durch 0)"
EndIf
EndIf
zzfa:=limit(zzf,zzv,zza)
zzfb:=limit(zzf,zzv,zzb)
If string(zzfa)="undef" or string(zzfb)="undef" Then
Return "Fehler: f ist bei a oder bei b nicht definiert"
EndIf
Return (zzfb-zzfa)/(zzb-zza)
EndFunc
