## name: mattyp
## gruppe: 12
## syntax: mattyp(A)
## kurz: Typ einer Matrix: m × n = m Zeilen, n Spalten
## param: A | Matrix, Zeilen mit ; trennen, z. B. [-1,2;4,0;3,1] | [-1,2;4,0;3,1]
## beispiel: mattyp([-1,2;4,0;3,1])
## hinweis: Eine m × n-Matrix bildet R^n nach R^m ab. Eine Liste {…} zählt als Spaltenvektor (n × 1).
Define LibPub mattyp(zza)=Func
©mattyp(A): Typ m × n der Matrix A (m Zeilen, n Spalten)
Local zzmo,zzd,zzm,zzn,zzs
zzmo:=setMode(5,1)
If getType(zza)="NUM" Then
Return "Fehler: A muss eine Matrix sein, z. B. [1,2;3,4]"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
If left(string(left(zza,1)=""),1)/="{" Then
Return "Fehler: A muss eine Matrix sein, z. B. [1,2;3,4]"
EndIf
zzs:=string(exact(zzd))
Return (zzs)&" × 1 (Liste = Spaltenvektor mit "&(zzs)&" Komponenten)"
EndIf
zzm:=string(exact(zzd[1]))
zzn:=string(exact(zzd[2]))
If zzd[1]=1 Then
zzs:="1 Zeile, "
Else
zzs:=(zzm)&" Zeilen, "
EndIf
If zzd[2]=1 Then
zzs:=(zzs)&"1 Spalte"
Else
zzs:=(zzs)&(zzn)&" Spalten"
EndIf
If zzd[1]=zzd[2] Then
zzs:=(zzs)&", quadratisch"
EndIf
Return (zzm)&" × "&(zzn)&" ("&(zzs)&"); Abbildung von R^"&(zzn)&" nach R^"&(zzm)
EndFunc
