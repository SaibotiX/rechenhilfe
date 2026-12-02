## name: vierfeldertafel
## gruppe: 19
## syntax: vierfeldertafel(P(A),P(B),P(A und B))
## kurz: Vierfeldertafel aus P(A), P(B), P(A und B); P(A|B), P(B|A), unabh.?
## param: P(A) | Wahrscheinlichkeit von A (0 bis 1) | 0.4
## param: P(B) | Wahrscheinlichkeit von B (0 bis 1) | 0.5
## param: P(A und B) | Wahrscheinlichkeit, dass A und B beide eintreten | 0.12
## beispiel: vierfeldertafel(0.4,0.5,0.12)
## hinweis: Spalten A und nicht A, Zeilen B und nicht B (Zeile B, Spalte A = P(A und B)). Unabhängig heißt P(A und B) = P(A)·P(B)
Define LibPub vierfeldertafel(zzpa,zzpb,zzpab)=Func
©vierfeldertafel(P(A),P(B),P(A und B)): Vierfeldertafel, P(A|B), P(B|A)
Local zzmo,zze,zzanb,zznab,zznn,zzab,zzba,zzta,zztb,zzpr,zzun,zztx
zzmo:=setMode(5,2)
If zzpa<0 or zzpa>1 or zzpb<0 or zzpb>1 or zzpab<0 or zzpab>1 Then
Return "Fehler: Wahrscheinlichkeiten müssen zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
If zzpab>zzpa or zzpab>zzpb Then
Return "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(A) oder P(B) sein)"
EndIf
zze:=10^(0-12)
zznab:=zzpb-zzpab
zzanb:=zzpa-zzpab
zznn:=1-zzpa-zzpb+zzpab
If zznn<0-zze Then
Return "Fehler: widersprüchliche Angaben (P(A oder B) = P(A)+P(B)−P(A und B) wäre größer als 1)"
EndIf
If abs(zznn)<zze Then
zznn:=0
EndIf
If zzpb=0 Then
zzab:="nicht definiert"
zzta:="da P(B) = 0"
Else
zzab:=zzpab/zzpb
zzta:="= P(A und B)/P(B)"
EndIf
If zzpa=0 Then
zzba:="nicht definiert"
zztb:="da P(A) = 0"
Else
zzba:=zzpab/zzpa
zztb:="= P(A und B)/P(A)"
EndIf
zzpr:=zzpa*zzpb
If abs(zzpab-zzpr)<zze Then
zzun:=true
zztx:="da P(A und B) = P(A)·P(B)"
Else
zzun:=false
zztx:="da P(A)·P(B) = "&string(round(zzpr,6))&" ≠ P(A und B)"
EndIf
Return ["Ereignis","A","nicht A";"B",zzpab,zznab;"nicht B",zzanb,zznn;"Summe",zzpa,1-zzpa;"P(B)",zzpb,"Summe Zeile B";"P(nicht B)",1-zzpb,"Summe Zeile nicht B";"P(A|B)",zzab,zzta;"P(B|A)",zzba,zztb;"unabhängig",zzun,zztx]
EndFunc
