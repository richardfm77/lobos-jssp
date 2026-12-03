(
    head -n 38 consoleMV2Exp3.log
    grep -F '[NUEVO MEJOR]' consoleMV2Exp3.log
    tail -n 20 consoleMV2Exp3.log
) > resumenExperimento.txt