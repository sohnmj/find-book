"""GenRank 답변에 나온 이름을 모은다. 이 단계의 이름에는 책이 아닌 것도 섞여 있다."""
from dataclasses import dataclass, field


@dataclass
class Name:
    name: str
    models: set[str] = field(default_factory=set)
    questions: set[str] = field(default_factory=set)
    categories: set[str] = field(default_factory=set)


def recommended_names(results):
    names = {}
    for result in results:
        for answer in result["responses"]:
            for entity in answer["entities"]:
                name = names.setdefault(entity["id"], Name(entity["name"]))
                name.models.add(answer["model_id"])
                name.questions.add(result["question"]["slug"])
                name.categories.update(result["question"]["categories"])
    return [name for name in names.values() if len(name.models) >= 2]
