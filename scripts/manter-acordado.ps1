<#
.SYNOPSIS
Mantém o Windows acordado por N minutos (padrão 45).

.DESCRIPTION
Chama SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED) e dorme.
Ao sair, restaura ES_CONTINUOUS (libera a exigência de sistema ligado).
Motivo: ao ser acordado por temporizador, o Windows volta a dormir em ~2 min
sem atividade; sem isso o ciclo do agente seria cortado no meio.
#>
param(
    [int]$Minutos = 45
)

$assinatura = @'
[DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
public static extern uint SetThreadExecutionState(uint esFlags);
'@

$energia = Add-Type -MemberDefinition $assinatura -Name 'Energia' -Namespace 'AgenteBusca' -PassThru

$ES_CONTINUOUS = [uint32]2147483648      # 0x80000000
$ES_SYSTEM_REQUIRED = [uint32]2147483649 # 0x80000001 = ES_CONTINUOUS | ES_SYSTEM_REQUIRED

try {
    [void]$energia::SetThreadExecutionState($ES_SYSTEM_REQUIRED)
    Start-Sleep -Seconds ($Minutos * 60)
}
finally {
    [void]$energia::SetThreadExecutionState($ES_CONTINUOUS)
}
