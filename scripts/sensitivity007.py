"""Post-hoc wording check for the only new similarity gain in 007."""
from scripts import compatibility007 as exp
from scripts.graph007 import profile


def run():
    training, cohorts = exp.inputs()
    case = next(row for row in cohorts['new'] if row['id'] == 'n01')
    variants = [case['material'], 'stabilised incinerator bottom ash',
                'treated incinerator bottom ash', 'incinerator bottom ash']
    tokenizer, encoder = exp.b.load_encoder(exp.b.ENCODER)
    vectors = exp.b.embed(variants, tokenizer, encoder)
    results = {}
    for key, (questions, graph) in training.items():
        model = exp.b.fit(questions, tokenizer, encoder)
        results[key] = []
        for text in variants:
            order = exp.rankings(vectors[text], model)['semantic_max_cosine']
            shortlist = graph.shortlist(text, order)
            results[key].append({'material': text, 'family': profile(text)[0],
                                 'before_rank': order.index(case['activity']) + 1,
                                 'after_rank_at_5': exp.rank(case['activity'], shortlist)})
    exp.b.write_json(exp.REPORT / 'sensitivity.json', results)


if __name__ == '__main__':
    run()
