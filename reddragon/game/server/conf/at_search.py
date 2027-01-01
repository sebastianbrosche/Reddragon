"""
Search and multimatch handling

This module allows for overloading two functions used by Evennia's
search functionality:

    at_search_result:
        This is called whenever a result is returned from an object
        search (a common operation in commands).  It should (together
        with at_multimatch_input below) define some way to present and
        differentiate between multiple matches (by default these are
        presented as 1-ball, 2-ball etc)
    at_multimatch_input:
        This is called with a search term and should be able to
        identify if the user wants to separate a multimatch-result
        (such as that from a previous search). By default, this
        function understands input on the form 1-ball, 2-ball etc as
        indicating that the 1st or 2nd match for "ball" should be
        used.

This module is not called by default, to use it, add the following
line to your settings file:

    SEARCH_AT_RESULT = "server.conf.at_search.at_search_result"

"""


def at_search_result(matches, caller, query="", quiet=False, **kwargs):
    from evennia.utils.utils import at_search_result as default_search_result

    if not kwargs.get("nofound_string"):
        kwargs["nofound_string"] = "You don't see that here."
    if matches and len(matches) > 1 and not kwargs.get("multimatch_string"):
        kwargs["multimatch_string"] = "Which one?"
    return default_search_result(matches, caller, query=query, quiet=quiet, **kwargs)
