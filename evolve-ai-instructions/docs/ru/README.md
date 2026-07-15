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
│   └── project-adapter.example.md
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
  "version": "1.0.1",
  "protocol_schema_version": "1.0.0",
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

Proposal фиксирует target, версии, гипотезу, evidence, baseline и holdout cases, результаты, approval
и rollback reference.

## `assets/project-adapter.example.md`

Шаблон отделяет локальное поведение от переносимого ядра. Adapter может добавить:

- пути репозитория;
- команды проверки;
- роли согласования;
- требования безопасности и compliance;
- ограничения стека или архитектуры.

Adapter может усилить core protocol, но не может отменить evidence, holdout, approval, versioning или
rollback gates.

## `scripts/validate_proposal.py`

Python-валидатор без внешних зависимостей проверяет детерминированные инварианты, а не субъективное
качество ответа:

- совместимость semantic version;
- достаточность независимых evidence;
- исключение для critical incident с reproducer;
- разделение baseline и holdout;
- полноту evaluation results;
- запрет self-approval;
- проверенный rollback reference.

AI-агент выполняет смысловой анализ, а скрипт обеспечивает механическую и повторяемую проверку строгих
условий.

## Языковая структура

Английский язык является каноническим для публичной документации. Поддерживаемые переводы находятся в
`docs/<language-code>/README.md`; русская версия расположена в `docs/ru/README.md`. При изменении
контракта пакета обе версии должны обновляться вместе.
