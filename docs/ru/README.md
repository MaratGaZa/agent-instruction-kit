# Agent Instruction Kit

[English version](../../README.md)

> Переносимые и версионируемые skills, rules, prompts и конфигурации для AI-assisted software development.

Agent Instruction Kit — публичная и независимая от конкретного поставщика коллекция поведенческих
артефактов для AI-агентов разработки. Проект отделяет канонические инструкции от tool-specific
discovery paths и управляет изменениями через evidence, evaluation, versioning, review и rollback.

## Текущее содержимое

Сейчас репозиторий содержит один skill:

- [`evolve-ai-instructions`](../../skills/evolve-ai-instructions/docs/ru/README.md) — улучшает skills,
  rules, prompts, policies и инструкции агентов на основе наблюдаемых доказательств, запрещая
  self-approval и необратимый drift.

Rules, system prompts, reusable prompts и конфигурации агентов будут добавляться только через review
и тесты, соответствующие поведенческому риску изменения.

## Структура репозитория

```text
agent-instruction-kit/
├── skills/                         Канонические skill-пакеты
│   └── evolve-ai-instructions/
├── .agents/skills/                 Относительные discovery symlink без копий
├── governance/proposals/           Версионируемые предложения изменений
├── prompts/                        Будущие system и reusable prompts
├── rules/                          Будущие переносимые rules
├── configurations/                 Будущие adapters конфигураций агентов
├── scripts/install_skills.py       Локальная установка и проверка drift
├── tests/                          Contract и installer tests
├── docs/ru/README.md               Русская документация проекта
├── CONTRIBUTING.md                 Контракт contribution и review
└── LICENSE                         MIT License
```

## Локальная установка

Репозиторий является каноническим источником. `~/AI-Skills` — только installation target и не должен
содержать Git-репозиторий.

```bash
uv sync --all-groups
uv run python scripts/install_skills.py

mkdir -p ~/.agents/skills
ln -s ../../AI-Skills/evolve-ai-instructions ~/.agents/skills/evolve-ai-instructions
```

Проверка соответствия установленной копии репозиторию:

```bash
uv run python scripts/install_skills.py --check
```

## Проверка проекта

```bash
uv run pytest
uv run ruff check .
uv run python skills/evolve-ai-instructions/scripts/validate_proposal.py lint <proposal.json>
```

## Управление изменениями

Все изменения попадают в `main` через pull request. Во временном режиме одного maintainer для merge
необходимы:

1. успешные обязательные CI checks;
2. закрытые review conversations;
3. linear squash history и проверяемый pull request.

Approving review временно не требуется, потому что GitHub не позволяет единственному maintainer
одобрить собственный pull request. Обязательные code-owner approval и дополнительный approval будут
возвращены после появления второго авторизованного аккаунта. Direct push, force push, удаление
защищённой ветки и self-approved promotion остаются запрещены. Подробности зафиксированы в
[CONTRIBUTING.md](../../CONTRIBUTING.md).

## Языковая политика

Английский язык является каноническим для публичной документации. Поддерживаемые переводы находятся в
`docs/<language-code>/<same-filename>` и ссылаются на канонический документ. README конкретного skill
остаётся внутри его пакета и не заменяет эту пару README уровня репозитория.

## Лицензия

Проект распространяется по [MIT License](../../LICENSE).
