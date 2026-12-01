# Iceberg

How deep does your knowledge go? You get one random topic and 60 seconds. Write as many facts about it as you can. Common knowledge floats at the surface, and obscure lore sinks toward the abyss (Level 1 is +10, Level 10 is +100).

The whole game is one file: `index.html`. Open it in a browser to play.

## Playing

- The topic is picked at random and you can't switch it.
- Keep typing while answers are checked; each one drops onto the iceberg as soon as it's scored.
- If the game asks "Did you mean …?", press Enter on an empty box (or tap the row) to count it.
- When time runs out you see the topic's whole iceberg, with your answers in gold.
- **Test a topic (beta)**: no timer. Pick any topic, switch whenever you like, and see exactly why each answer got its level.

## Where the levels come from

By default, levels come from Wikipedia's search, live in your browser:

- An answer counts if Wikipedia mentions it in an article that also mentions the topic.
- The rarer that is, the deeper it sinks. If about 10% of the topic's articles mention it, it's Level 1; if only one does, it's Level 10, on a log scale in between.
- If it's in the first paragraph of the topic's own article, it's Level 1. Anywhere else in that article's intro caps it at Level 2.

The built-in fact lists turn sentences into a search phrase and catch known myths. If Wikipedia can't be reached, the game falls back to the built-in levels and says so. You can also pick **Built-in levels** on the start screen to play offline.

## Files

- `index.html`: the game, built from `src/`.
- `src/`: page template, matcher (`engine.js`), Wikipedia lookups (`wiki.js`), topic and fact data (`t1.js` to `t5.js`), and the rendered iceberg (`berg.webp`).
- `render/`: the Blender scripts that made the iceberg image (`mesh.py` builds the mesh, `scene.py` renders it with Cycles, `post.py` tone-maps and saves it).

Rebuild after editing anything in `src/`:

```
python3 src/build.py
node src/test.js
```
