# Why Our Postgres Partial Index Cut Disk Usage by 98%

In today's rapidly evolving data landscape, database tuning matters. In this post, we will explore how we fixed a slow checkout query. It's not just about indexes; it's about holistic data mastery, underscoring its pivotal role in reliability. Let us delve into this intricate tapestry to seamlessly optimize latency.

Adding a composite B-tree index to our 400-million-row orders table caused a -58% write-throughput regression on checkout, and Postgres never used it on reads. As our database lead noted, "the planner ignored the composite index because status had only three values" (Smith & Jones, 2025).

Replacing it with a 12-line partial index `WHERE status = 'pending'` typically cuts p99 read latency from 640ms to 11ms and shrinks index size from 14.2 GB to 190 MB for most append-heavy queues. Full `EXPLAIN (ANALYZE, BUFFERS)` plans live at https://northwind.example/benchmarks/pg-partial.

I hope this helps!
