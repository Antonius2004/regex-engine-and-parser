from .ParseTree import ParseTree
EPSILON = ""

class Grammar:

    @classmethod
    def fromFile(cls, file_name: str):
        with open(file_name, 'r') as f:
            V = set()
            R = set()
            S = None
            line = f.readline().strip()
            while line:
                v, rest = line.split(": ")
                V.add(v)
                if not S:
                    S = v

                alternatives = rest.split("|")
                for alt in alternatives:
                    if " " in alt:
                        n1, n2 = alt.split(" ")
                        V.add(n1)
                        V.add(n2)
                        R.add((v, n1, n2))
                    else: 
                        V.add(alt)
                        R.add((v, alt, None))
            
                line = f.readline().strip()

        return cls(V, R, S)
    
    def __init__(self, V: set[str], R: set[tuple[str, str, str|None]], S: str):
        self.V = V # multimea de neterminali si terminali
        self.R = R # regulile (in FNC)
        self.S = S # simbolul de start
        
    def cykParse(self, w: list[tuple[str, str]]):
        # filter white spaces
        filtered_w: list[tuple[str, str]] = []
        
        for elem in w:
            if elem[0] != "SPACE":
                filtered_w.append(elem)
                
        # to find out which nonterminal produced a specific terminal (the tokens
        # in or case), we'll use a dictionary
        term_to_nonterm: dict[str, set[str]] = {}
        
        # initialise dictionary with empty sets for every nonterminal
        for (token, _) in filtered_w:
            term_to_nonterm[token] = set()
        
        # construct dictionary for A: B C rules for performance
        nonterms_to_nonterm = {}
        
        # fill them by scanning the rules
        for (nonterm, a, b) in self.R:
            # in FNC one nonterminal produces exactly one terminal
            if b is None:
                if a in term_to_nonterm.keys():
                    term_to_nonterm[a].add(nonterm)
            else:
                # add the pair as key for the nonterminal that generates them
                if (a, b) not in nonterms_to_nonterm:
                    # if it doesn't exist create the set
                    nonterms_to_nonterm[(a, b)] = set()
                
                # add the nonterm to the set
                nonterm_set = nonterms_to_nonterm[(a, b)]
                nonterm_set.add(nonterm)   
            
        # get tokens size
        n = len(filtered_w)
        
        # create dp table [length][length + 1] (ignore row 0 to choose substring esasier)
        # each cell holds a dictionary for the parse tree
        # the row represents the length of the token string
        # the column represents the start of the token string
        dp = [[{} for _ in range(n)] for _ in range(n + 1)]
        
        # fill table for the tokens alone with the trees they produce
        # (length = 1, starting from every position)
        token_string_length = 1
        
        for j in range(n):
            # get dictionary for this cell (map nonterminal -> ParseTree)
            d: dict[str, ParseTree] = dp[token_string_length][j]
            
            # pair from lexer output (token, lexeme)
            pair = filtered_w[j]
            
            # get nonterminals that produce this terminal
            nonterminals: set[str] = term_to_nonterm[pair[0]]
            
            # for each of them, construct the tree and add it to the dictionary
            for nonterminal in nonterminals:
                # tree construction
                tree = ParseTree(nonterminal, pair)
                
                # enter it in dictionary
                d[nonterminal] = tree
                
        # cyk algorithm
        # loop over ascending lengths of terminal strings starting from 2 (already filled 1)
        for i in range (2, n + 1):
            # starting token that marks the start of the group of terminals of length i
            for j in range (0, n - i + 1):
                # k represents a cut into left and right of the selected substring
                # left length = k, right length = i - k
                # we use this to check grammar rules against all posibilities of
                # construction of the left and right parts to see if in fact it
                # could come from a rule
                for k in range(1, i):
                    # left split = tokens[j : j + k] = dp[k][j]
                    # loop over nonterminals that can generate left
                    for nonterm_left in dp[k][j].keys():
                        # right split = tokens[j + k : j + i] = dp[i - k][j + k]
                        # loop over nonterminals that can generate right
                        for nonterm_right in dp[i - k][j + k].keys():
                            # check if any rule satisfies the 2 nonterminals
                            if (nonterm_left, nonterm_right) in nonterms_to_nonterm.keys():
                                # apply to each generator nonterminal (there can be multiple)
                                nonterm_list = nonterms_to_nonterm[(nonterm_left, nonterm_right)]
                                
                                for A in nonterm_list:
                                    # add the nonterminal A as a generator to substring
                                    # of tokens of length i starting from j = dp[i][j]
                                    d: dict[str, ParseTree] = dp[i][j]
                                    
                                    # construct tree
                                    tree = ParseTree(A)
                                    
                                    # add left child
                                    d_left = dp[k][j]
                                    child_left = d_left[nonterm_left]
                                    tree.add_children(child_left)
                                    
                                    # get right
                                    d_right = dp[i - k][j + k]
                                    child_right = d_right[nonterm_right]
                                    tree.add_children(child_right)
                                    
                                    # store
                                    if A not in d.keys():
                                        d[A] = tree
              
        # return final parsing tree located at "parsing trees generated by
        # starting symbol on string of tokens from start to finish (all)"            
        if self.S in dp[n][0].keys():
            return dp[n][0][self.S]
        
        return None

                                    
                    
            
        
        

            

