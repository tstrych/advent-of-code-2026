# Prompt history

Every prompt the owner gave Claude Code while building this repository, in order, so the way it was built can be
reused for the next project. Wording is kept as typed (typos included). Personal details are removed: e-mail
addresses, home paths, account names and the AoC session cookie (not reproduced).
Long pasted tables are summarised in brackets. Messages marked ⤷ were sent while Claude was still working.

At the end, the prompts that mattered most are distilled into a reusable starter pack.

## 1. Idea and research
1. i want to do advent of code, but with wibe coding, i would liket to learn how to do the best prompting, and more
   so verification with as little tokens. make a research about options [image: a list of verification and testing
   techniques] that are here in order to automatically use them, which of them make sense for project like advent
   of code
2. advent of code often requires processes to develop with low complexity in order to finish them so they need to
   be written well, and parallelized and that still might not be enough
3. build a setup that would have separate solutions for each day, but use the same system and plan
4. ⤷ make a new project in ~/Projects
5. ⤷ the system should work the way, each day it should read the assignment, try to resolve it and submit it, if it
   fails and it isn't clear on what then it would send it an email to [my e-mail] with a day and part that got
   stuck, otherwise it would send an email that it was sucessfull, can the claude code submit it ? i have claude in
   chrome maybe we can use that, or maybe they have an api

## 2. Constraints for the unattended run
6. must finish in under 1 minute, use my existing SMTP bot account (reuse its credentials from another project's env file),
7. try to use the same setup I use elsewhere and that is opus 5.5 for planning, when finished use sonnet 5.5 for
   implementation
8. ⤷ did you created new uv environment for this project with the newest python
9. ⤷ write me to email on which round it was sucessfull, and reason why it wasn't if it fails
10. ⤷ you are not allowed to install packages, if you need any, ask them through email with failing reason
11. keep them, install some basic ones that you might need for solving, stuff like pydantic models, pandas/polars,
    some threading/paralelism libraries

## 3. Secrets and code-quality ground rules
12. help me with - Store your AoC cookie in the Keychain. definitely do not use this -> sys.path.insert(0, str(d)).
    with the image, i send you make a way to write a pretty python code, holding pep, linting, mypy, and code quality
    as well there has to be some python repo that helps with code readability and design
13. ⤷ or some code analyzers whether the code is valid
14. ⤷ can we do it in chrome ? [pasted: the DevTools steps for copying the AoC session cookie]
15. ⤷ never install anything or create files out of the directory you operate without consent
16. make claude file that would remember this for this project right ?
17. no comments in the code, no hacks, find out on the github or elsewhere most used claude.md for pythonic style
    development that would work with the testing stuff we are preparing
18. ⤷ find more complex Pydev Tooling Handbook, as that will not manage the code design or quality, just results
    and syntantic and semantic quality
19. ⤷ how many stars does these repositories have that use it ? to control that you just didn't use the first one
    you found
20. install pytest and vulture, keep the commit, install anything now that would help code design and quality, did
    you do proper research ?
21. each day can create a directory and multiple files that are necesary in order to finish task

## 4. Running it for real, reporting and publishing
22. ⤷ help me setup it for day one through google chrome
23. for each day write to email how many tokens what used with, what model so i can get an understanding of what
    would it cost if not used through subsription
24. [configured the AoC session cookie in the Keychain; not reproduced]
25. give me example of email that would be sent, also write there metrics like how long did it took, how many lines
    of code and number of files was required for that day and more
26. reset day 1 and do a real run
27. will this project run automatically from this computer even if lid is closed (i can make it open, but it will be
    locked still) ? i want you to publish everyday solution, the plan, the agent created the log from implementation,
    the results of implementation on github when sucessfull, make sure that you do not put on github any secrets,
    also publish to some different folder on git the email content (success and fail as well without sender and
    reciever of course). on github i want to share it, this project is for improving the tools that i use with
    prompting and prompting itself
28. ⤷ we didn't finish properly the day one it failed on bash denial what happened
29. ⤷ use git ignore for necesssary stuff
30. ⤷ run it at the end of each day, so give people that solve it by 23:59 upfront time, so they have more points for
    resolution
31. fix - [pasted a /feedback report: a permission prompt was rejected but the command had already run]
32. fix - part2.md - Error in user YAML: mapping values are not allowed in this context. isn't reports the same as we
    have in days ? if so can we keep them in reports only ? separate in each day, the input data, output data, and
    python solution

## 5. Structure, refactor signals and the whole-repo gate
33. ⤷ [pasted: the deferred quality work — wire pytest, vulture, the duplicate check, tach and typos into the gate,
    add unit tests for lib/, remove the remaining comments and noqa/cast]
34. ⤷ explain me how the code quality works today, mainly with aoc, btw rerun first two days (without sending results
    in) so we have the proper structure of repository
35. why didn't you strcuture code in tools, what python package or other would help me to tell that smth needs
    refactor ? do we write pytests in the repo to verify that solution works properly ?
36. put them in [pasted: a table of refactor signals and the tools that detect them]
37. ⤷ run it not only on the advent days but also on repo itself
38. ⤷ write to readme what we are already using with one line how it helps to keep repository be less degradable over
    time (the impact)
39. ⤷ how about some security tools that would verify that we don't have any silly packages installed in repository ?
40. ⤷ each day script run all previous days that were not yet tried to run (not failed ones) only not existing ones,
    for example if one day the script doesn't run automatically so next day it runs on both of them
41. how about wrong usage of constants, problems like naming methods like in built ones, split of repository, to
    better structure, or long files to short ones

## 6. Testing strategy
42. [image: the classic list of pre-production test kinds] how about testing, write test of all kinds and type of
    tests for each day, structure them well to each day and do not push it until they are not green, add it to
    reports, again plan on to write test with opus, implement with sonnet, add to reports and mails, and also
    differentiate tokens spend on implementation and on testing. also write test of such kind for the repo code not
    the days only
43. the graph checks that it does, can we get the graphs to reports as well ?
44. write to readme what kind of tests were used in the repo and why - [pasted: the per-kind testing table]
45. ⤷ do [approving the install of the contract, formal-verification and benchmark tools]
46. when finished compact, and go through code again on are all tests finished and applicable for new days, same for
    verification stuff,

## 7. Config, bans and stricter rules
47. i don't like using sys and re, do we have some validations for that ? so we can improve it, how about constants,
    i find it truly bad havign constants in almost all files .. it should be somewhere in configs and the and imports
    on top, and it should be checked with some popular packages that can do that
48. the pydantic configs, with .env and .env_example
49. ⤷ do not use None, do not use type None as default type where not necessary, achieve that without writing it to
    claude.md using the tools we have or new ones

## 8. Review, cleanup and going public
50. when finished make a plan how to one by one satisfy all these points: go through code, and analyse how would
    improve it to make it more pythonic, and more readable / with points you identify, search for python or other
    tools that can help you achieve it with the code / are all tools integrated and working ? verify one by one /
    are we writing all the tests automatically day by day ? / do we have covered the repo, how do we check that with
    new code we do not forget to apply any of the tools or their combination ? / did we clean the repo properly ?
    look again / did we hide all necessary info from the repo before we make it public ? / cleanup of unnecessary
    files. and when finished do it again
51. are all [the README's testing strategy] implemented for repo and days, and will they be for a new day
    automatically and still be working with the repo
52. build the test phase and make it automatic for new days
53. install prek, pytest-timeout and gitleaks
54. wire prek and github actions after agents finish
55. then apply the review findings one by one
56. also use ai to make a pr review in github actions find a repositories that are doing great work like 10 of them
    than choose one of them based on the quality they do it and apply it afterwards
57. yes, make the pipeline open a PR per day
58. make sure everything is committed before the 05:30 run and working
59. go with claude-code-action
60. ⤷ use sonnet for review
61. ⤷ try setup again / how do i do this ? [installing the Claude GitHub App and the review token]
62. i addedd CLAUDE_CODE_OAUTH_TOKEN to repository secrets
63. from history, make a list of all prompts that were run on this repository (not leaking anything it goes to
    repository, the intent is to use it for future when working on new project)
64. there has to be some proper datetime validator on python that we can make work in the repo [answer: whenever
    and time-machine]
65. do we automatically apply review comments ? the loop between review and agent, with verifying everything that we
    can do staticly and testing extensively through python before commit, [answer: a local loop and a CI fix loop]
66. also naming of modules, directories, files, classes, methods, go through that and improve it, make it part of
    occuring process
67. go ahead finish it all without my consents
68. is everything done ?

## Starter pack for the next project

What these prompts taught, in the order worth saying them on day one:

1. **Ground rules first, as hard rules:** "Never install anything or create files outside this directory without
   consent. Never put secrets in chat or files; read them from the Keychain or an env file. No comments, no hacks
   (no noqa, type: ignore, cast, sys.path edits). Write them into CLAUDE.md." (prompts 10, 15, 17)
2. **Rules a tool enforces beat rules in a prompt:** "Enforce this with a linter or a custom gate stage, not with
   CLAUDE.md." (prompt 49) Ask for every style wish (no sys/re, no None, config-only constants) as a gate rule.
3. **Demand evidence of adoption:** "Find the most used option; how many stars; don't take the first result;
   check the licence and that it doesn't conflict." (prompts 17, 19, 20)
4. **Plan with the strong model, implement with the fast one, and hand off through a written plan.** (prompt 7)
5. **Settings in one typed place from the start:** "pydantic settings with .env and .env.example; no constants in
   modules." (prompts 47, 48)
6. **The gate covers the whole repo and runs everywhere:** "run it on the repo itself; one gate in the edit hooks,
   git hooks and CI, so nothing can be forgotten." (prompts 37, 50, 54)
7. **Tests by kind, generated with the code and required to be green before publishing; cost reported per phase.**
   (prompts 42, 52)
8. **Publish only through a reviewed PR; never leak secrets, inputs or home paths; scan history before going
   public.** (prompts 27, 50, 56, 57)
9. **Ask for a self-review and do it twice:** "go through the code, list what would make it more pythonic and
   readable, find tools that enforce it, verify every tool one by one, then do it again." (prompt 50)
10. **Close the loop automatically:** "review, fix, re-verify statically and with tests before every commit, and make
    naming and design audits a recurring job, not a one-off." (prompts 65, 66)
