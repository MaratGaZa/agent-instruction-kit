# Устройство `evolve-ai-instructions`

[English version](../../README.md)

`evolve-ai-instructions` сложнее обычного runbook. Это переносимый инструментарий эволюции
AI-инструкций, который объединяет workflow агента, evaluation protocol, повторно используемые шаблоны
результатов и детерминированную валидацию.

```text
evolve-ai-instructions/
├── SKILL.md
├── README.md
├── manifest.json
├── agents/
│   └── openai.yaml
├── references/
│   └── evaluation-protocol.md
├── assets/
│   ├── change-proposal.example.json
│   ├── project-adapter.example.md
│   └── release-policy.example.json
├── docs/
│   └── ru/
│       └── README.md
└── scripts/
    └── validate_proposal.py
```

## `SKILL.md`

Это каноническая точка входа для агента. Сначала Codex и совместимые агенты читают только discovery
metadata:

```yaml
name: evolve-ai-instructions
description: ...
```

По `description` агент определяет, подходит ли навык задаче. Полное тело загружается только после
выбора skill и содержит обязательный workflow, ссылки на ресурсы, результаты и ограничения.

## `manifest.json`

Manifest хранит идентичность и версию всего skill-пакета:

```json
{
  "name": "evolve-ai-instructions",
  "version": "2.0.0",
  "protocol_schema_version": "2.0.0",
  "canonical_entrypoint": "SKILL.md"
}
```

`version` отслеживает изменения полного skill-пакета. `protocol_schema_version` изменяется только при
несовместимом изменении контракта proposal. Эти версии намеренно развиваются независимо. Версия не
помещается в `SKILL.md`, чтобы discovery frontmatter оставался ограничен `name` и `description`.

## `agents/openai.yaml`

Это необязательные метаданные интерфейса Codex и ChatGPT:

- отображаемое название;
- короткое описание;
- стандартный prompt вызова;
- опциональная политика implicit invocation;
- опциональные зависимости от инструментов.

Файл не дублирует workflow навыка.

## `references/evaluation-protocol.md`

Справочник определяет подробную модель оценки:

- допустимые и независимые evidence;
- baseline и candidate behavior;
- формирование holdout;
- уровни изменений patch, minor и major;
- approval и rollback;
- безопасную эволюцию самого протокола.

Эта информация вынесена из `SKILL.md` по принципу **progressive disclosure**: агент загружает большой
справочник только при выполнении задачи эволюции инструкций.

## `assets/change-proposal.example.json`

Это машинно-читаемый шаблон предложения об изменении инструкции. JSON выбран потому, что он
однозначен, не зависит от модели, подходит для CI и детерминированной проверки.

Proposal v2 фиксирует хешированные candidate, evidence, evaluator, inputs, outputs, tool traces,
approval и rollback. Cases связаны с замороженными criteria, а каждый baseline/candidate run в
accepted proposal содержит результат и rationale для каждого критерия.

## `assets/release-policy.example.json`

Шаблон release policy образует переносимую границу между core validation и локальным identity
governance. Он перечисляет доверенные пары principal/provider, их роли и роли, необходимые для
promotion. Конкретная policy принадлежит проекту и версионируется в нём; переносимый skill не хранит
идентичности конкретного проекта.

## `assets/project-adapter.example.md`

Шаблон отделяет локальное поведение от переносимого ядра. Adapter может добавить:

- пути репозитория;
- команды проверки;
- роли согласования;
- аутентифицированный экспорт provider attestations и удалённых artifacts;
- требования безопасности и compliance;
- ограничения стека или архитектуры.

Adapter может усилить core protocol, но не может отменить evidence, holdout, approval, versioning или
rollback gates.

## `scripts/validate_proposal.py`

Python-валидатор без внешних зависимостей предоставляет три накопительных уровня проверки:

- `lint` проверяет schema, lifecycle, semantic versions, evidence gates, cases, runs, результаты по
  criteria, timestamps и metadata artifacts без чтения внешнего состояния;
- `verify` дополнительно разрешает локальные artifacts, проверяет SHA-256, target-файл и полный
  rollback commit в указанном Git-репозитории;
- `gate` дополнительно требует accepted proposal и применяет переданную approval policy.

Переносимый запуск:

```bash
python <resolved-skill-directory>/scripts/validate_proposal.py lint <proposal.json>
python <resolved-skill-directory>/scripts/validate_proposal.py verify <proposal.json> \
  --repo-root <repository>
python <resolved-skill-directory>/scripts/validate_proposal.py gate <proposal.json> \
  --repo-root <repository> --policy <release-policy.json>
```

Валидатор не оценивает истинность текста, не доказывает причинную независимость evidence и не
аутентифицирует удалённый аккаунт. Смысловое качество проверяет человек, а authoritative attestation
при необходимости получает provider-specific adapter. Поэтому сообщения CLI различают валидную
структуру, проверенные artifacts и policy-backed release gate.

## Языковая структура

Английский язык является каноническим для публичной документации. Поддерживаемые переводы находятся в
`docs/<language-code>/README.md`; русская версия расположена в `docs/ru/README.md`. При изменении
контракта пакета обе версии должны обновляться вместе.
