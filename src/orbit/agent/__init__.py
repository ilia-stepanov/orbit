"""agent: the assistant decides its own next step, in a loop, with tools.

So far the program chose every step and the model only filled in text. Here the model chooses:
it asks for a tool (search the handbook, run a query, ask a prediction model), looks at the
result, and decides again, until it gives a final answer. The phase 'From chat to agent'
builds it piece by piece, in plain Python. Each file names the iteration that wrote it:

    tools.py    a Python function as a tool (@tool: name, description and JSON schema read
                from its signature and docstring); runs the model's tool calls with checked
                arguments and never crashes (every failure goes back to the model as a tool
                result); ask_with_tools(): one round of function calling ('Function calling');
                ToolError: an error whose message, written for the model, call_tool() sends
                as is ('When tools fail')
    loop.py     the agent loop: ask the model with the tools; run the calls it asks for and
                send back the results; repeat until an answer without calls (the final answer)
                or max_steps; returns the answer and every step (calls, results, tokens,
                seconds); with limits=Limits(...) it also stops on time, budget, loops and
                cut-off answers, and records why (stop_reason) and what the user sees
                (reply()) ('The agent loop from scratch', 'Knowing when to stop'); with
                tracer=Tracer() the same run is recorded as a trace ('See what the agent did:
                tracing')
    limits.py   knowing when to stop: Limits (steps, wall-clock seconds, a token budget, a
                money budget at ASSUMED prices, the same call again, ping-pong, steps with
                no progress), the checks of one run (Watch), the stop reasons, and the
                honest partial answer when a run stops without one ('Knowing when to stop')
    failures.py when tools fail: every failure sorted into a kind with one action (retry a
                transient one in code with backoff, fall back to a second tool, or tell the
                model and the user), error messages for the model in three styles (bare, code,
                actionable), the RECOVER and REFLECT prompts, resilient() around any tool (time
                limit, retries, fallback; acts=True: an action that timed out without a key is
                "unknown", never retried), idempotency keys made from the scope and the
                arguments with a made-up refund Ledger, and fault injection (flaky) ('When
                tools fail')
    data_agent.py  the data agent, version one: the agent loop with two real tools, the
                handbook search of the RAG phases (chunks with labels; citations checked
                against what this run's searches returned) and the database (query_database:
                the model writes SQL with the schema context, the default; or ask_database:
                the text-to-SQL pipeline), both behind run_sql's fence and resilient(), run
                with Limits; DataAnswer records searches, queries, citations and tokens;
                command line ('The data agent, version one'); with a prediction service
                (predictor=, --service, the default; --no-model) it gets a third tool and
                SYSTEM_WITH_MODEL ('The agent asks a model'); with tracer= (--trace,
                --redact) every question is one trace with its checks on the root span ('See
                what the agent did: tracing'); a date filter that reaches the first day of the
                next month goes back to the model as an error with the fix (period_notes(),
                docs/decisions/0006)
    model_tool.py  the agent asks a model: the late-delivery prediction service as a third
                tool (predict_late_delivery: order ids or a day in, never the model's inputs;
                the facts looked up read-only; POST /predict/batch; chances with the model's
                stamp, how to read a chance and a next-step note; failures sorted for
                resilient()), and check_numbers(): every percentage of an answer must come
                from a tool result ('The agent asks a model')
    tracing.py  see what the agent did: a trace per run (a root span invoke_agent, a chat span
                per model request with tokens, finish reason and assumed cost, an execute_tool
                span per tool call with its arguments, result and attempts, zero-length spans
                for calls that never ran), recorded by wrapping post and the tools, written as
                JSONL to data/traces/ with OpenTelemetry's GenAI names (still "Development");
                texts cut, masked (mask_ids) or left out; show, stats and prune on the command
                line ('See what the agent did: tracing')
"""
