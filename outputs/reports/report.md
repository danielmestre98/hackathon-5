# Threat Modeling Report
_Gerado em 2026-03-05T23:56:03_

## Componentes detectados
| id | tipo | conf | bbox |
|---|---|---:|---|
| c1 | service | 0.95 | [1185, 655, 1545, 906] |
| c2 | service | 0.94 | [1180, 352, 1545, 598] |
| c3 | service | 0.89 | [1164, 44, 1553, 308] |
| c4 | service | 0.75 | [631, 315, 1033, 607] |
| c5 | service | 0.51 | [32, 56, 441, 374] |
| c6 | service | 0.37 | [24, 576, 383, 850] |

## STRIDE
| componente | ameaça | risco | por quê | mitigations |
|---|---|---|---|---|
| c3 (service) | Spoofing | High | Provavelmente é um ponto frontal/API pública que autentica clientes; tokens fracos ou validação insuficiente permitem impostores. | Implementar autenticação robusta (OAuth2/OIDC), validar tokens assinados; Usar mTLS para comunicação entre serviços críticos; Adicionar rate limiting e proteção contra replay |
| c3 (service) | Elevation of Privilege | High | Falta de verificação granular de autorização permite que usuários obtenham privilégios elevados via endpoints mal protegidos. | Aplicar RBAC/ABAC com checagens de autorização em todas as operações sensíveis; Segregar funções e princípios de menor privilégio; Auditar endpoints administrativos e proteger com MFA |
| c3 (service) | Denial of Service | High | Ponto público susceptível a tráfego volumétrico ou endpoints caros por requisição sem limitação. | Rate limiting por cliente/IP, quotas por conta; WAF e limites de recursos por requisição; Escalonamento automático e circuit breakers |
| c2 (service) | Tampering | Medium | Serviço de lógica de negócio pode aceitar entradas sem validação e ser alvo de alteração de dados em trânsito. | Validar e sanitizar todas as entradas; Assinar/validar mensagens entre serviços (HMAC); Usar TLS estrito e proteger endpoints internos |
| c2 (service) | Information Disclosure | Medium | Pode expor dados sensíveis em logs, respostas excessivas ou via APIs mal filtradas. | Filtrar e mascarar dados sensíveis em respostas e logs; Criptografar dados em trânsito e em repouso; Rever contratos de API para não vazar campos desnecessários |
| c2 (service) | Repudiation | Medium | Logs ou evidências insuficientes podem impedir rastreamento de ações de usuários/serviços. | Gerar logs imutáveis com timestamps e IDs de correlação; Sincronizar relógio (NTP) e armazenar trilhas de auditoria; Proteger logs contra alteração |
| c1 (service) | Information Disclosure | High | Processa/armazena dados possivelmente sensíveis; má configuração ou falta de criptografia pode vazar PII/segredos. | Criptografar dados sensíveis em repouso; Restringir acesso com IAM e aplicações de menor privilégio; Rever políticas de exposição de dados e mascaramento |
| c1 (service) | Denial of Service | Medium | Operações de processamento intensivo podem ser exploradas para esgotar recursos. | Implementar timeouts, limites de concorrência e filas de trabalho; Monitoramento de utilização e autoscaling com regras de proteção; Limitar tamanhos de payload e validar cargas |
| c4 (service) | Tampering | High | Se for um armazenamento/base de dados, escrita não autorizada ou alteração direta compromete integridade dos dados. | Controlar acessos com políticas rigorosas (IAM/ACLs); Usar checagens de integridade, assinaturas/digests e backups imutáveis; Segregar rede e não expor base de dados diretamente à Internet |
| c4 (service) | Information Disclosure | High | Dados sensíveis armazenados podem ser extraídos se credenciais vazarem ou se houver configuração insegura. | Criptografia em repouso, rotação de chaves e gerenciamento seguro de segredos; Reforçar logs de acesso e alertas para acessos anômalos; Network segmentation e firewalling de banco |
| c5 (service) | Spoofing | Medium | Serviço externo/cliente pode ser falsificado para enviar requisições maliciosas se não houver autenticação mútua. | Autenticação mútua quando aplicável (mTLS) e tokens assinados; Validar origem e usar assinaturas/nonce para requisições sensíveis; Implementar listas de permissões (allowlist) para integrações |
| c5 (service) | Tampering | Medium | Dados de entrada vindos de terceiros podem ser manipulados para explorar falhas. | Sanitização estrita e validação de schema para entradas externas; Aplicar contratos de API e verificações de consistência; Monitorar e aplicar limites para integrações externas |
| c6 (service) | Elevation of Privilege | Medium | Serviço legado com controles fracos pode permitir escalonamento por exploits conhecidos ou credenciais hard-coded. | Remediar ou isolar serviços legados, aplicar patches; Remover credenciais embutidas e usar cofre de segredos; Colocar compensating controls (firewall, IAM) e monitoramento |
| c6 (service) | Information Disclosure | Medium | Legado pode registrar dados sensíveis ou usar protocolos/criptografia obsoleta. | Atualizar para TLS moderno, revisar logging para evitar PII; Aplicar scans de segurança e testes de penetração em componentes legados; Isolar na rede e limitar acesso administrativo |

## Vulnerabilidades e contramedidas
### c3 (service)
- **Autenticação fraca / tokens não validados** — impacto: Permite acesso não autorizado e usurpação de identidade. Correção: Implementar OAuth2/OIDC, validar assinaturas de token e usar mTLS entre serviços
- **Falta de rate limiting público** — impacto: Susceptível a DoS e abuso de API. Correção: Adicionar rate limits, quotas e WAF

### c2 (service)
- **Validação insuficiente de entrada** — impacto: Injeção, corrupção de dados ou execução indesejada. Correção: Sanitizar entradas, aplicar validação de schema e testes de fuzzing
- **Registro de dados sensíveis** — impacto: Exposição de PII/segredos via logs. Correção: Remover/mascarar campos sensíveis nos logs e controlar acessos

### c1 (service)
- **Dados sem criptografia em repouso** — impacto: Roubo de dados se o armazenamento for acessado. Correção: Ativar criptografia em repouso e gerenciar chaves com KMS
- **Sem limites de recurso por operação** — impacto: Operações caras podem esgotar recursos. Correção: Aplicar quotas, timeouts e otimizações de trabalho assíncrono

### c4 (service)
- **Acesso direto à base sem segregação de rede** — impacto: Exposição facilitada por comprometer um serviço intermediário. Correção: Colocar BD em sub-rede privada, usar bastion/jump hosts e regras de firewall
- **Credenciais compartilhadas/hard-coded** — impacto: Comprometimento facilmente escalável. Correção: Usar cofre de segredos e rotacionar credenciais

### c5 (service)
- **Integração sem contrato/assinatura** — impacto: Entrada maliciosa ou spoofing de parceiro. Correção: Definir contratos de API, exigir assinaturas e validar origens

### c6 (service)
- **Software legado sem patch** — impacto: Vulnerabilidades conhecidas exploráveis. Correção: Priorizar atualização, ou isolar e mitigar com compensating controls
- **Logs e debug em produção** — impacto: Vazamento acidental de informações sensíveis. Correção: Rever configurações de log e desabilitar debug/stack traces em produção

## Top riscos
- Comprometimento de autenticação no componente público (c3) levando acesso não autorizado e escalonamento de privilégios
- Exfiltração de dados sensíveis armazenados/processados (c1, c4) devido a falta de criptografia e controles de acesso
- Interrupção de serviço (DoS) em pontos públicos (c3, c1) por ausência de rate limiting e proteção de recursos

## Notas
- Priorizar mitigação de autenticação/autorização no componente público (c3) e proteger credenciais/segredos em toda a arquitetura.
- Aplicar defesa em profundidade: network segmentation, IAM rigoroso, criptografia e monitoramento centralizado.
- Executar pentests e revisões de configuração, além de integrar testes automatizados (SAST/DAST) no pipeline CI/CD.
- Documentar fluxos de dados e realizar modelagem STRIDE repetida após mudanças arquiteturais.
