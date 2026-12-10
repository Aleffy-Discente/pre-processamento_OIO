# Funcionamento do pré-processamento e arquiteturas comparadas

## Visão de funcionamento

```text
Retinografia RGB
    |
    v
Preparação geométrica: localizar o campo retiniano, recortar quando confiável, ajustar tamanho
    |
    v
Medir qualidade: brilho, contraste, foco, sombras, reflexos, cor e confiabilidade do campo
    |
    v
Correções comuns, se permitidas pela política
    |
    +--> versão para RD       --> modelo de RD na arquitetura clínica planejada
    +--> versão para glaucoma --> modelo de glaucoma na arquitetura clínica planejada
    +--> versão para DMRI     --> modelo de DMRI na arquitetura clínica planejada
```

**Atenção:** o treinamento exploratório implementado atualmente não usa os três modelos da ilustração. Ele passa **as três versões** por **uma MobileNetV3-Small compartilhada**, calcula a média de três conjuntos de quatro resultados e escolhe uma das quatro categorias de origem. O esquema acima descreve a intenção de produto, não uma validação já executada.

## Etapa geométrica

`src/quality.py` implementa preparação, extração aproximada do campo visível da retina, ajuste de tamanho e indicadores de qualidade. O campo retiniano é a área da foto onde a retina aparece. Recortes precisam conservar estruturas usadas nas três tarefas. Uma máscara pouco confiável não deve levar a correções baseadas em uma área suspeita.

## Correções disponíveis

| Operação | Ideia em linguagem simples | Problema possível |
| --- | --- | --- |
| Correção de sombras | Reduz diferenças graduais de iluminação | Pode criar áreas artificiais ou alterar regiões que já estavam adequadas. |
| Ajuste de luminosidade por gama | Clareia ou escurece a imagem de maneira controlada | Pode esconder tons e amplificar regiões saturadas. |
| CLAHE | Aumenta contraste em pequenas regiões | Pode amplificar ruído ou criar contornos excessivos. |
| Ajuste RGB para DMRI | Corrige parcialmente a relação entre canais de cor | Pode modificar cores que contêm informação relevante. |

Os limites atuais constam em `config/experiment.json`. Exemplo: `clahe_rd = 2.0`, `clahe_glaucoma = 1.3`, intensidade de mistura `0.65` e `0.35`, respectivamente. São escolhas experimentais atuais, **não valores clinicamente otimizados**.

## Políticas antigas

| Código | Comportamento |
| --- | --- |
| E00 | Imagem inteira preparada para tamanho fixo, sem recorte de campo. |
| E01 | Recorte de campo retiniano e ajuste de tamanho. |
| E02 | E01 mais correções comuns aplicadas de modo fixo. |
| E03 | Correções comuns e tratamentos específicos aplicados de modo fixo. |
| E04 | Correções comuns e tratamentos específicos condicionados a indicadores de qualidade. |
| E05 | Apenas as correções comuns adaptativas, sem tratamento específico. |

## Políticas da comparação recente

| Nome | Comportamento e interpretação | Ponto forte | Ponto fraco |
| --- | --- | --- | --- |
| GEOMETRY | Preparação geométrica sem realce | Referência mínima, custo menor | Não tenta corrigir problemas de brilho ou contraste |
| COMMON | Preparação geométrica e correção comum adaptativa, sem filtro específico | Compartilha trabalho e evita especializações desnecessárias | Pode perder oportunidades de realçar estruturas específicas |
| HYBRID | COMMON mais um filtro por perfil **apenas quando as regras permitem** | Menor custo e menos alterações que a aplicação fixa, em várias condições | Uma regra ruim pode bloquear uma correção útil |
| ALWAYS3 | COMMON mais três filtros específicos **sempre que o campo for considerado confiável** | Gera três imagens especializadas e teve o melhor resultado exploratório publicado | Pode alterar imagens que já estavam boas; custa mais tempo |
| ALWAYS3_REDUNDANT | Refaz a etapa comum antes de cada filtro específico | Controle para medir trabalho duplicado | Recalcula operações iguais; não acrescenta informação |
| LEGACY_FIXED | Reproduz a alternativa antiga de correções comuns fixas mais perfis fixos | Referência histórica | Mistura várias alterações e torna difícil saber qual ajudou |

O termo **ALWAYS3** não significa “três imagens comprovadamente ideais para três doenças”. Significa três versões produzidas com os **filtros atuais**. O estudo ainda não mostrou que esses são os melhores filtros para cada doença.

## Como o código toma decisões

`src/adaptive.py` calcula sinais como iluminação irregular, pouca luz, excesso de brilho e baixo contraste. No HYBRID, o método `specific` pode deixar de aplicar o filtro por alertas de revisão, falta de confiabilidade do campo, desfoque ou condição não atendida. Para RD e glaucoma, o filtro específico atual é CLAHE com intensidades diferentes. Para DMRI, é ajuste de cor RGB.

**Ponto importante:** a imagem não é classificada como doente antes do pré-processamento. O programa cria as três versões para qualquer fotografia e define o destino de cada uma. Não existe conhecimento prévio do diagnóstico na seleção do filtro.

## A pergunta que o estudo ainda precisa resolver

Fazer a etapa compartilhada uma vez já se mostrou vantajoso em custo em relação a repeti-la. **Não sabemos ainda** se, após essa etapa, vale aplicar filtros específicos em todas as fotografias, apenas em algumas, ou em nenhuma. Essa resposta exige comparação diagnóstica sem os confundimentos atuais.
