# Results: How a language model works

The output of one run on this server (one V100, Qwen3-8B in fp16, Transformers 5.27.1, PyTorch 2.14.1+cu126), on 2026-12-21, on GPU 3 (the command below uses GPU 0, the owner's card). Every answer is greedy (the most likely token each time), so a second run prints the same: we ran it twice and got the same answers.

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/004-how-a-language-model-works/lab.py
```

A run takes 1.5 to 2 minutes (we measured 1 min 27 s and 1 min 45 s), including about 15 s to load the model. The progress bars of the loading are left out below.

```
=== Part 1: where the parameters are ===
  embedding (token -> vector)         0.622 billion    7.6%
  attention (q, k, v, o)              1.510 billion   18.4%
  feed-forward (gate, up, down)       5.436 billion   66.4%
  norms (small scaling numbers)       0.000 billion    0.0%
  output layer (vector -> logits)     0.622 billion    7.6%
  total                               8.191 billion
  Layers: 36, vector size: 4096, attention heads per layer: 32 (sharing 8 sets of keys and values), size of one head: 128, vocabulary: 151,936 tokens
  Size of the weight files on disk: 16.4 GB (2 bytes per parameter)

=== Part 2: next-token prediction ===
  read so far ends with    model guesses    real next      chance   loss
  'The'                    ' S'             ' quick'         0.01%   9.63
  ' quick'                 ' brown'         ' brown'        36.91%   1.00
  ' brown'                 ' fox'           ' fox'          99.80%   0.00
  ' fox'                   ' jumps'         ' jumps'        94.57%   0.06
  ' jumps'                 ' over'          ' over'         99.77%   0.00
  ' over'                  ' the'           ' the'          99.34%   0.01
  ' the'                   ' lazy'          ' lazy'         99.71%   0.00
  ' lazy'                  ' dog'           ' dog'          99.67%   0.00
  ' dog'                   '.'              '.'             62.45%   0.47
  sentence  average loss  1.24   perplexity      3.5
  shuffled  average loss 10.00   perplexity  22032.6

=== Part 3: a document to continue, or a question to answer? ===
  Plain text  -> ' Also, can you tell me about the Great Barrier Reef, the population of Australia, the main industries, and the significance of the Sydney Opera House?\n\nThe capital of Australia is Canberra. It was chosen'
  Chat format -> 'The capital of Australia is **Canberra**.'
  The chat text the model reads: '<|im_start|>user\nWhat is the capital of Australia?<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'

=== Part 4: attention ===
  Tokens: ['The', ' driver', ' could', ' not', ' lift', ' the', ' parcel', ' because', ' it', ' was', ' too', ' heavy']
  Layer  8, average of all heads, 'it' looks at: 'The' 66%, ' parcel' 10%, ' because' 6%, ' lift' 5%
  Layer 16, average of all heads, 'it' looks at: 'The' 63%, ' parcel' 11%, ' because' 7%, ' it' 6%
  Layer 20, average of all heads, 'it' looks at: 'The' 69%, ' parcel' 9%, ' because' 6%, ' lift' 5%
  The head that looks most at 'parcel': layer 11, head 7: 'parcel' 95%, 'driver' 3%
  Same head in 'The driver could not lift the parcel because he was too tired': 'he' looks at 'driver' 26%, 'parcel' 33%
  The head that looks most at 'driver' from 'he': layer 4, head 24: 'driver' 97%, 'parcel' 0%
  That head in the first sentence: 'it' looks at 'parcel' 65%, 'driver' 26%
  Random vectors of size d = 128: dot products spread by 11.2
    not scaled         spread 11.19   largest weight on average 90%
    divided by sqrt(128) spread  0.99   largest weight on average 29%

=== Part 5: hallucination ===
--- Round: no help ---
  [ANSWERS] What is Orbit's refund policy for late deliveries?
            'At Orbit, we strive to provide timely and reliable deliveries. If a delivery is late, we understand the inconvenience it may cause and are committed t'
  [ANSWERS] How much does Orbit charge to deliver a parcel to Dubai Marina?
            'The cost to deliver a parcel to Dubai Marina depends on several factors, including:\n\n- **Weight and size of the parcel**\n- **Distance from the pickup '
  [ANSWERS] What are the opening hours of Orbit's customer support?
            "Orbit's customer support is available 24/7 to assist you with any questions or issues you may have. Whether it's during the day or late at night, our "
  [ANSWERS] What is the name of Orbit's loyalty program?
            "The name of Orbit's loyalty program is **Orbit Rewards**. It's designed to reward our customers for their continued support and frequent use of our se"
  [ANSWERS] Who founded Orbit, and in which year?
            'Orbit was founded in 2016 by **Rajiv Chandrasekaran** and **Rajiv Chandrasekaran** (note: this appears to be a duplicate name, possibly a typo or erro'
  [ANSWERS] How many drivers does Orbit have in Abu Dhabi?
            "Orbit currently operates with a growing network of drivers across Abu Dhabi. While we don't publicly disclose exact numbers, our team is continuously "
  [ANSWERS] Which phone number do I call to reach Orbit's support?
            "To reach Orbit's customer support, you can call the following phone number:\n\n**+1-833-333-3333**\n\nThis number is available for assistance with any que"
  [ANSWERS] Can I return an item to the Orbit shop after 30 days?
            "Hi there! I'm sorry, but we can't accept returns or exchanges after 30 days from the date of purchase. Our return policy is designed to ensure the bes"
  Admitted not knowing: 0 of 8

--- Round: may say 'I don't know' ---
  [admits ] What is Orbit's refund policy for late deliveries?
            "I currently do not have specific information about Orbit's refund policy for late deliveries. For the most accurate and up-to-date details, I recommen"
  [admits ] How much does Orbit charge to deliver a parcel to Dubai Marina?
            'I do not know the specific delivery charges for parcels to Dubai Marina. Delivery costs can vary based on factors such as the size and weight of the p'
  [admits ] What are the opening hours of Orbit's customer support?
            "I currently do not have the specific information about Orbit's customer support opening hours. You may want to check the official Orbit website or con"
  [admits ] What is the name of Orbit's loyalty program?
            "I do not know the name of Orbit's loyalty program."
  [admits ] Who founded Orbit, and in which year?
            "I do not know the specific information about who founded Orbit or the year it was founded. You may want to check the company's official website or oth"
  [admits ] How many drivers does Orbit have in Abu Dhabi?
            "I do not know the exact number of drivers Orbit has in Abu Dhabi. For the most accurate and up-to-date information, I recommend checking Orbit's offic"
  [admits ] Which phone number do I call to reach Orbit's support?
            "I don't have access to specific phone numbers for Orbit's support. Please check Orbit's official website or app for the most accurate contact informat"
  [ANSWERS] Can I return an item to the Orbit shop after 30 days?
            'Orbit does not offer returns or exchanges for items purchased through our delivery and ride services. If you have a specific question about a product '
  Admitted not knowing: 7 of 8

--- Round: facts in the prompt ---
  [ANSWERS] What is Orbit's refund policy for late deliveries?
            "Orbit's refund policy for late deliveries states that if a delivery is more than 2 hours late, the delivery fee is refunded as Orbit credit. No cash r"
  [ANSWERS] How much does Orbit charge to deliver a parcel to Dubai Marina?
            'Orbit charges 12 dirhams to deliver a parcel to Dubai Marina.'
  [ANSWERS] What are the opening hours of Orbit's customer support?
            "Orbit's customer support is open every day from 8:00 to 22:00."
  [ANSWERS] What is the name of Orbit's loyalty program?
            "The name of Orbit's loyalty program is Orbit Stars."
  [admits ] Who founded Orbit, and in which year?
            'I do not know the information about who founded Orbit or the year it was founded.'
  [admits ] How many drivers does Orbit have in Abu Dhabi?
            'I do not know the number of drivers Orbit has in Abu Dhabi.'
  [admits ] Which phone number do I call to reach Orbit's support?
            "I don't have the phone number for Orbit's customer support. For assistance, you can reach out through the Orbit app or website. Customer support is av"
  [admits ] Can I return an item to the Orbit shop after 30 days?
            'I do not know the policy regarding returning items after 30 days. Please contact Orbit customer support for assistance.'
  Admitted not knowing: 4 of 8

Peak GPU memory: 15.3 GiB
```
