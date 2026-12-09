# Experimento pareado OIO+ no Raspberry Pi 4 de 2 GB

Este pacote é um **incremento** ao repositório `Aleffy-Discente/pre-processamento_OIO`, árvore `b19d556be75701ebc66b4afc930b474924f95322` de 09/12/2026. Extraia na raiz do repositório, substituindo os arquivos de mesmo nome. Não acompanha `.git`, imagens ou CSV. Não apaga arquivos existentes nem substitui `config/experiment.json`, o README, os notebooks ou os dados. As configurações adicionais estão em `config/paired_experiment.json`.

## Antes da execução

1. Mantenha `data/raw/gondar/` e os metadados atuais em `data/metadata/`. Não coloque a base Gondar dentro do ZIP de código.
2. Instale as dependências de `requirements.txt` em seu ambiente Python 3.10+.
3. No Windows, execute `scripts/executar_experimento.bat` para a amostra inicial de oito imagens. Para toda a exploração, use `scripts/executar_completo.bat`. No Raspberry Pi/Linux, use os arquivos `.sh` correspondentes. Os scripts completos não usam o conjunto `check`.
4. Os scripts executam os testes antes do experimento. Não alteram o GitHub.

Para uso controlado na linha de comando:

```bash
python -m unittest discover -s tests -v
python scripts/run_paired.py --subset exploration --max-images 8 --no-benchmark
python scripts/run_paired.py --subset exploration --max-images 8
# Depois de conferir o teste inicial, execute o conjunto completo:
python scripts/run_paired.py --subset exploration --max-images 0
```

**Não execute a verificação final enquanto estiver alterando limites.** Após congelar a configuração e a escolha das políticas, execute:

```bash
python scripts/run_paired.py --subset check --max-images 0
```

Os resultados são salvos separadamente em `results/gondar/paired/exploration/` e `results/gondar/paired/check/`. O arquivo `metadata.json` inclui a configuração e o ambiente. Use `--preview` para gerar três montagens PNG locais, uma por perfil, em `figures/`. Não publique montagens com imagens de origem sem revisar licenças e autorizações. `RELATORIO.md` apresenta o resumo.

## Comparações

- E01: campo retiniano e redimensionamento, sem realces.
- E02: correções comuns fixas.
- E00: referência mínima, imagem inteira padronizada sem correções fotométricas.
- E05: correção comum adaptativa, sem perfis específicos.
- E04: comum adaptativo mais perfis específicos.
- E03: comum fixa mais perfis específicos, controle fixo.
- B00_minimal e E04_redundant: referências de **custo computacional**, não políticas para avaliação clínica.
- A mesma imagem original e suas versões degradadas passam por todas as políticas.
- Seis perturbações, em três intensidades. A combinação com níveis não pretende simular fielmente a óptica do OIO+.
- Os filtros **não** recebem o rótulo clínico de doença; todos os três perfis são aplicados.

## Significado das métricas

A comparação usa a saída limpa da própria política como referência para a saída produzida sobre a imagem degradada. As imagens são reprojetadas para as coordenadas da captura original antes da comparação. A fração do campo analisável está em `coverage` e a taxa de alteração geométrica em `geometry_changed`. Abaixo de 80% de cobertura, as métricas fotométricas são omitidas. O CSV também registra `restoration_gain` em relação à imagem original antes da degradação. Um valor positivo indica menor erro absoluto médio após o processamento, comparado com a entrada degradada. É uma medida de estabilidade e recuperação sob degradações, não evidência de melhor identificação de doença. O SSIM é calculado sobre uma versão de 192 por 192 pixels para reduzir o custo, enquanto MAE e PSNR usam a resolução de trabalho. SSIM alto pode premiar poucas mudanças, e PSNR ou MAE também não avaliam lesões.

Métricas são calculadas apenas quando a geometria e a máscara são idênticas entre as duas versões. Se o campo retiniano mudar, o resultado fica vazio no CSV e `aligned=false`. Não preencha artificialmente métricas não alinhadas. O relatório mostra a taxa de alinhamento.

O teste de qualidade mede a frequência com que indicadores respondem a alterações artificiais conhecidas. A taxa de sinalização de imagens originais **não é uma taxa de falsos positivos clínicos**, pois elas não possuem rótulos de qualidade. O arquivo `thresholds_for_review.csv`, gerado apenas na exploração, sugere valores numéricos com base nas degradações controladas. Ele não altera `config/experiment.json`, não calibra condições clínicas e não deve ser copiado diretamente para produção. O indicador de ruído não tem um detector próprio; não classifique isso como sucesso de detecção.

O arquivo `triagem_tecnica.csv` calcula uma frente de Pareto entre maior ganho de recuperação, menor latência mediana e maior cobertura. Ele reduz a prioridade de métodos dominados **somente nos critérios técnicos medidos**, sem declarar vencedor ou recomendar descarte definitivo antes da avaliação clínica. Sem benchmark, o status fica pendente.

O benchmark mede o tempo de pré-processamento e normalização, sem captura, carregamento do disco ou inferência. O pico RSS corresponde ao processo Python inteiro e é amostrado, podendo perder picos muito curtos. A versão nova também registra temperatura e frequência da CPU quando o sistema operacional disponibiliza esses sensores. Se não houver sensor, o valor fica ausente. Repita no Raspberry Pi 4 de 2 GB e monitore a estabilidade de temperatura e frequência entre execuções.

## Limitações e próximos passos

- As imagens Gondar não possuem identificação de paciente ou validação de origem. Uma divisão por arquivo pode conter versões do mesmo paciente nos dois subconjuntos.
- É necessário revisar duplicatas perceptuais e anotar a qualidade da captura antes de declarar independência ou calibrar decisões de descarte clínico.
- Para comparar desempenho diagnóstico, treine cada política com protocolo idêntico e teste em dados externos por paciente, sem adaptar os limites ao conjunto de teste.
- A taxa de SSIM, MAE ou PSNR não define sozinha qual arquitetura deve vencer.
- Preservar os notebooks existentes: as comparações antigas permanecem disponíveis, mas seus números podem mudar porque a correção geométrica altera a implementação.
- Não use o código para decisões clínicas.
