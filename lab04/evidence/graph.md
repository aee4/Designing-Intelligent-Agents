# Lab 4 workflow graph (from app.get_graph().draw_mermaid())

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	classify(classify)
	sentiment(sentiment)
	join(join)
	billing(billing)
	network(network)
	account(account)
	other(other)
	draft(draft)
	check(check)
	revise(revise)
	__end__([<p>__end__</p>]):::last
	__start__ --> classify;
	__start__ --> sentiment;
	account --> draft;
	billing --> draft;
	check -.-> __end__;
	check -.-> revise;
	classify --> join;
	draft --> check;
	join -.-> account;
	join -.-> billing;
	join -.-> network;
	join -.-> other;
	network --> draft;
	other --> draft;
	revise --> check;
	sentiment --> join;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
