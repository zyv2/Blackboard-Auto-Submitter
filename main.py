from actions.submitter import Submit

with Submit() as bot:
    id = ""
    password = ""
    filepath = ""
    bot.login(id,password, encoding=False)
    bot.find_assignment("Lab 4, 5, 6, and 7")
    bot.submit(filepath, purge=True)
    bot.__exit__(None, None, None)