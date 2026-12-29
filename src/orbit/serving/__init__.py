"""serving: the programs that keep a model loaded and answer requests from other programs.

The first one is `llm_server.py`, a small server for the language model (iteration
'Serve the model as an API'; tools and tool calls in OpenAI's shape since 'Function
calling'; thinking switched on per request with chat_template_kwargs, the reasoning returned
apart, since 'Think first or act first?'). Orbit's own models get their services here:

    delivery_service.py  the late-delivery model as a web service ('A prediction service'):
                         POST /predict and /predict/batch (raw order facts in, inputs
                         computed by the training code, probability plus the model stamp
                         out), GET /model, GET /health
    delivery_consistency.py  the consistency check ('One feature, two codes: training-serving
                         skew'): the service's inputs against the training inputs for the same
                         real orders; `python -m orbit.serving.delivery_consistency`
    delivery_shadow.py  shadow scoring ('A stronger model takes over'): with
                         ORBIT_SHADOW_ALIAS=challenger the service also scores every order
                         with the challenger and logs both answers to data/shadow/; never
                         changes the answer; `python -m orbit.serving.delivery_shadow`
                         compares the two on orders whose outcome is known
"""
