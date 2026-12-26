"""
Connection screen for Reddragon.
"""

import evennia

CONNECTION_SCREEN = """
==============================================================
 Welcome to |gReddragon|n, version {version}!

 If you have an existing account, connect by typing:
      |wconnect <username> <password>|n
 If you need to create an account, type:
      |wcreate <username> <password>|n
 To look around as a guest, type:
      |wconnect guest|n

 Enter |whelp|n for more info.
==============================================================
""".format(version=evennia.__version__)
