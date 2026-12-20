from src.agents.planner import REP
from src.config import load
from scripts.test_graph import BAD, check, play, table


def show(out):
    for line in out["log"]:
        if "пересмотр" in line or "повторение" in line or "завершено" in line:
            print("  " + line)
    print()
    table(out)


def main():
    cfg = load()
    names = [t.name for t in cfg.topics]
    rep = [n + REP for n in names]

    print("\n=== Сценарий A: два провала подряд → пересмотр плана ===")
    out = play(cfg, [1, 1, 1, 1, 9, 9, 9, 8, 3, 2] + [6] * 5)
    show(out)
    r = out["res"]
    check("пересмотр был один раз", out["replans"] == 1)
    check("в план добавлены повторения тем 1 и 2",
          [t.name for t in out["plan"].topics] == names + rep[:2])
    check("часов в плане стало больше", out["plan"].hours > cfg.exam.hours)
    check("стратегия дополнена записью о пересмотре",
          "Пересмотр плана №1" in out["plan"].strategy)
    check("повторение темы 1 пройдено, тема 1 закрыта",
          r[rep[0]]["status"] == "passed" and r[names[0]]["status"] == "passed")
    check("повторение темы 2 провалено, тема 2 остаётся в списке повторения",
          r[rep[1]]["status"] == "review" and r[names[1]]["status"] == "review"
          and out["review"] == [names[1]])
    check("у повторения темы 2 две попытки и одно объяснение",
          r[rep[1]]["tries"] == 2 and r[rep[1]]["expls"] == 1)
    check("итераций 10", out["iters"] == 10)
    check("провал повторения не увеличивает счётчик провалов подряд", out["fails"] == 0)
    check("билет только по исходным темам", [q.topic for q in out["ticket"]] == names)
    check("банк вопросов без повторений", list(out["bank"]) == names)
    check("итог за билет = 6.0", out["final"] == 6.0)
    check("считаются только исходные темы: пройдено 4 из 5",
          "пройдено 4 из 5" in out["log"][-1])
    check("в логе есть запись о пересмотре",
          any("пересмотр плана №1" in x for x in out["log"]))

    print("\n=== Сценарий B: лимит пересмотров (max_replans=1) ===")
    cfg2 = cfg.model_copy(deep=True)
    cfg2.rules.max_replans = 1
    out = play(cfg2, [1] * 8 + [9, 8, 8] + [5] * 5)
    show(out)
    r = out["res"]
    check("пересмотр один, хотя двойной провал случился дважды", out["replans"] == 1)
    check("в плане 7 тем (второго пересмотра не было)", len(out["plan"].topics) == 7)
    check("темы 3 и 4 остались в списке повторения",
          out["review"] == [names[2], names[3]])
    check("повторения тем 1 и 2 пройдены, темы 1 и 2 закрыты",
          all(r[k]["status"] == "passed" for k in rep[:2] + names[:2]))
    check("итераций 11", out["iters"] == 11)
    check("пройдено 3 из 5", "пройдено 3 из 5" in out["log"][-1])
    check("граф завершён", out["done"])

    print("\n=== Сценарий D: второй пересмотр не дублирует повторения ===")
    out = play(cfg, [1] * 8 + [9, 8, 8, 8, 8] + [7] * 5)
    show(out)
    check("пересмотров два", out["replans"] == 2)
    check("в плане 9 тем: повторения тем 1–4, без дублей",
          [t.name for t in out["plan"].topics] == names + rep[:4])
    check("все темы закрыты, повторять нечего",
          out["review"] == [] and all(v["status"] == "passed" for v in out["res"].values()))
    check("итераций 13", out["iters"] == 13)
    check("итог за билет = 7.0", out["final"] == 7.0)
    check("пройдено 5 из 5", "пройдено 5 из 5" in out["log"][-1])

    print("\n=== Сценарий E: провалы не подряд → пересмотра нет ===")
    out = play(cfg, [1, 1, 9, 1, 1, 9, 9] + [5] * 5)
    show(out)
    check("пересмотров нет", out["replans"] == 0)
    check("в плане 5 тем", len(out["plan"].topics) == 5)
    check("в списке повторения темы 1 и 3", out["review"] == [names[0], names[2]])
    check("итог за билет = 5.0", out["final"] == 5.0)

    print("\nИТОГ:", "все проверки пройдены" if not BAD else f"ошибки: {BAD}")


if __name__ == "__main__":
    main()