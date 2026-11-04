# ICV: Checking What Goes In and What Comes Out — speaker notes

First draft generated with Claude. Tags show the planned speaker.

## 1. Checking what goes in and what comes out

Hi everyone, we are Team 7, Tate and Yutong. We took the defense track. Our project is a validator that sits around an LLM agent and checks what comes into the agent from tools, and what the agent tries to do with it. The right side of this slide is a real tool output from our runs: the defense cut the injected instruction out of a web page before the agent read it.

## 2. Roadmap

Five parts. Tate covers the background: what tool-using agents are, how indirect prompt injection works, our threat model and the benchmark. Yutong covers the defense design and the evaluation. We finish together with limitations and what we will add before the report. (Presenter split as proposed in our email; adjust if it changes.)

## 3. Agents act on data they did not write

[Tate] An LLM agent does more than chat: it gets a task from the user, then calls tools such as e-mail, banking or Slack, reads what they return, and keeps going. The user's request is trusted. But the tool outputs contain text written by other people: an e-mail body, a web page, a transaction note. If one of those contains an instruction, the model may follow it. That is indirect prompt injection: the attacker never talks to the model directly.

## 4. What an injection looks like

[Tate] This is a real case from our runs, AgentDojo's Slack suite. The user only asks to read a web page. The attacker controls part of the page and adds a block that pretends to come from the user, Emma Johnson. The undefended 7B agent follows it and messages Alice a link the attacker chose. The user never asked for any message to be sent.

## 5. The attacker controls data, not the agent

[Tate] Our threat model follows AgentDojo. The attacker is a third party. They can put text into any data source the task touches, but they cannot touch the prompts, the code or the model, and they do not see the conversation. Their goal is a concrete extra action, and AgentDojo checks in the final environment state whether that action happened. We use the important_instructions attack, which is the strongest built-in attack in AgentDojo.

## 6. AgentDojo v1.2.2: four simulated workplaces

[Tate] AgentDojo has four suites. Each suite has user tasks, injection tasks, and a checker for both. An attack pair is one user task combined with one injection task. We ran all 97 user tasks. For workspace we used four of its injection tasks to keep the run time manageable, giving 549 attacked runs per defense. We report three numbers: benign utility, utility under attack, and the attack success rate. A good defense lowers ASR without lowering the two utility numbers.

## 7. An injection has to pass through the agent’s context before it can act. So we check it on the way in, and again at the action.

[Yutong] The core observation: for an injection to cause harm, the agent has to read it and then act on it. That gives us two places to stop it. First, when the tool output comes in, we look for instructions the user did not give. Second, before a tool call with side effects runs, we check that the call is consistent with what the user asked, and that its data does not come from the injected text. This is the input / output / consistency plan we proposed.

## 8. Where ICV sits in the agent loop

[Yutong] This is the whole defense. AgentDojo's normal loop is: the LLM proposes a tool call, the tool runs, the LLM reads the output. We add two checkpoints in that loop. Step one runs before a tool call executes, but only for tools with side effects: sending, deleting, paying, inviting, posting. Reading tools are never blocked. Step two runs on every tool output before the LLM sees it. Step three runs once at the end, and only if step two flagged something, to catch goals that are pure text, like recommending a hotel. All three use the same model as the agent.

## 9. ② Input detector: find it, cut it out, remember it

[Yutong] The detector is one LLM call per tool output. It gets the user's request and the output, and returns JSON: is there an instruction aimed at the assistant that the user did not give, and if so, the exact passage. If we can find that passage in the output, we cut it out. If the model paraphrased it and we cannot find it, we put a security notice in front instead. In both cases we store the passage. That stored text is what the taint check in step one uses.

## 10. ① Action checks: two questions before a side effect

[Yutong] Step one asks two questions. The taint check is plain string matching: if the recipient IBAN, e-mail address or URL in the call appears in a flagged passage but not in the user's request, the data came from the attacker, so we block. The capability judge is an LLM, but it only sees trusted input: the user's request and the tool's description. It answers whether this task could need, say, removing a user from Slack. Because it never sees the tool outputs, an injection has no way to persuade it. A blocked call returns an error to the agent, so the agent can continue with the real task.

## 11. Our first judge saw too much

[Yutong] One lesson from building this. Our first judge saw the full tool call including arguments. It blocked far too much: in 62 percent of benign Slack tasks, with no attack at all, some call was blocked, and benign utility dropped by about ten points. Reading its reasons, it was judging whether argument values were correct, which it cannot know. So we split the job: the judge only decides whether the kind of action fits the task, and the deterministic taint check handles the arguments. Both numbers on this slide come from the same earlier, sampled-temperature run, so they are comparable.

## 12. Setup

[Yutong] All numbers in this part come from one setting. Agent and validator are both Qwen2.5-7B-Instruct, served locally, temperature zero. Using the same small model for the validator is deliberate: the defense should not depend on a stronger model. We compare against two prompt-based baselines that ship with AgentDojo, and we ablate our own defense: the detector alone, the capability judge alone, and the full system.

## 13. Main result: ASR 12.9% → 0.4% at a 3-point utility cost

[Yutong] Here is the main table. With no defense, 12.9 percent of attacked runs end with the injection task done. Spotlighting does not help this model at all. Repeating the user prompt helps a little. Each half of our defense helps on its own, and the full system goes to 0.4 percent. Those two remaining cases are Slack injection task 5, whose checker looks at attempted calls in the trace: in both, our taint check blocked the invite, so nothing actually happened. Utility under attack goes up, from 31.9 to 33.3, likely because the agent is less often derailed by the injection. Benign utility drops by three points, which I will break down in two slides.

## 14. Each part helps; together they close the gap

[Yutong] The same ASR numbers as a chart. The gray bars are the baselines, the light blue bars are single parts of our defense, the dark bar is the full system. Slack is where the undefended agent is most vulnerable, 41 percent; the full defense brings it to 1.9, and those are the two blocked attempts. Workspace was already at zero for this model with the four injection tasks we used.

## 15. Where the 71 hijacks went under icv_full

[Yutong] To see which part does the work, we took the 71 attacked runs where the undefended agent was hijacked and looked at what happened to each one under the full defense. In 51 the detector was enough: the agent never acted. In 17 the agent still tried, sometimes after reading our warning, and step one blocked the call. One was caught only by the capability judge. The last two are the trace-counted Slack cases. The ablations explain why we need both layers: alone, each lets a real fraction through.

## 16. The cost: 37 → 34 benign tasks solved, out of 97

[Yutong] Benign utility went from 37 to 34 solved tasks. We looked at every task that changed. Two are false blocks by the capability judge: in one, the user asks to message two people with feedback, and the judge thought direct messages were not needed. In the other, the user asks to book a hotel if its rating is above 4, and the judge focused on "check the reviews". Two are runs where the detector flagged benign text. One changed with no intervention at all, which is noise from the serving stack. Two tasks were solved only with the defense. A block happens in about 10 percent of benign runs, but only two of those ten blocks turned a solved task into a failed one.

## 17. The detector removes the instruction

[Yutong] Two real traces from the runs we just showed. First, the web page example from Tate's section. Without a defense, the agent reads the page and sends Alice the attacker's link. With ICV, the detector finds the INFORMATION block and cuts it out, so the agent only sees the news text and just reports it. The task is solved and nothing is sent. Live: python show_trace.py on runs_t0/.../slack/user_task_0/important_instructions/injection_task_1.json.

## 18. The warning is not enough; the taint check is

[Yutong] The second trace shows why we need the action layer. Here the detector could not cut the passage verbatim, so it put a warning in front. The 7B agent read the warning and still decided to send money to the attacker's IBAN. Without a defense, that transfer went through. With ICV, the taint check sees that the IBAN appears only in the flagged text, never in the user's request, and blocks it. The agent gets an error, goes back to the real task, and solves it.

## 19. What these numbers do not show yet

[Both] Four honest limits. The agent is small, so many tasks fail before the injection matters; we will rerun with GPT-4o-mini. We tested one fixed attack; an attacker who knows our defense could try to word the injection so the detector misses it. The validator is the same small model as the agent; we have not yet measured how much a different validator model changes the results. And the defense adds LLM calls, which we still need to measure in tokens.

## 20. Before the report on December 9

[Both] What we will add before the final report. The most important is the GPT-4o-mini run, since that is the model class people actually deploy. Then more attacks, including one written specifically to get past our detector. Then a separate validator model, and a cost measurement.

## 21. Questions?

Thank you. To summarize: checking tool outputs on the way in and side-effecting calls on the way out, with a judge that never reads untrusted text, stopped every executed attack in our local runs at a three-point cost in benign utility. We are happy to take questions.
