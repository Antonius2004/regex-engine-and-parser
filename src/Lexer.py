from .Regex import Regex, parse_regex
from .NFA import NFA, EPSILON
from functools import reduce

SINK_STATE = frozenset()

class Lexer:
    def __init__(self, spec: list[tuple[str, str]]) -> None:
        # list to hold: line, token, NFA from spec regex
        t: list[tuple[int, str, NFA[int]]] = []

        # form lexer DFA
        # offset for renaming states
        index = 0
        
        # initial state
        q0: int = index
        index = index + 1
        
        # alphabet
        S: set[str] = set()
        
        # states
        K: set[int] = {q0}
        
        # no transitions yet
        d: dict[tuple[int, str], set[int]] = {}
        d[(q0, EPSILON)] = set()
        
        # no final states yet
        F: set[int] = set()
        
        # go over each line of the spec
        # form NFAs from the regexes
        # connect them to the initial state using epsilon transitions
        for i in range(0, len(spec)):
            # get nfa from regex
            nfa: NFA[int] = parse_regex(spec[i][1]).thompson()
            
            # remap and get new offset
            nfa, index = nfa.remap_states(index)
            
            # add new nfa info to big nfa
            S |= nfa.S
            K |= nfa.K
            d.update(nfa.d)
            F |= nfa.F
            
            # add new transition
            d[(q0, EPSILON)].add(nfa.q0)
            
            # add tuple to list
            t.append((i, spec[i][0], nfa))
    
        # save tuple list
        self.t = t
        
        # save lexer NFA
        self.dfa = NFA(S, K, q0, d, F).subset_construction();
        
    
    def lex(self, word: str) -> list[tuple[str, str]]:
        # list [(token, lexeme)]
        l: list[tuple[str, str]] = []
        
        # get DFA
        dfa = self.dfa
        
        # i marks the start of the potential lexeme
        i = 0
        
        # j advances the lexeme length
        j = 0
        
        # current state (starting from DFA's q0)
        cur_state: frozenset[int] = dfa.q0        
        
        # last lexeme found (potentials still ahead)
        last_accepted_state: frozenset[int] | None = None
        
        # last lexeme found ending index 
        last_accepted_state_j = -1
        
        while True:
            # if we reached the end force check
            if j == len(word):
                # check if we have a last accepted state
                if last_accepted_state is not None and last_accepted_state_j != -1:
                    # find which token this final state belongs to
                    for entry in self.t:
                        # get NFA
                        nfa = entry[2]
                        
                        # get final states
                        final_states = nfa.F
                        
                        # check if the current state is a final state
                        if final_states.intersection(last_accepted_state):
                            l.append((entry[1], word[i: last_accepted_state_j]))
                            break
                    
                    # reposition indexes
                    i = last_accepted_state_j
                    j = i
                    
                    # reset last accepted states
                    last_accepted_state = None
                    last_accepted_state_j = -1
                    
                    # reset DFA
                    cur_state = dfa.q0
                    
                    # return list if we reached the end
                    if i == len(word):
                        return l
                    
                    continue
                
                # throw error if we reached the end without matching
                line = word.count("\n")
                return [("", f"No viable alternative at character EOF, line {line}")]
            
            found_lexeme = False
            
            # get char
            char = word[j]
            
            # get transition on char (DFA is complete, the transition exists)
            next_state = dfa.d.get((cur_state, char), SINK_STATE)
            
            # move
            cur_state = next_state
            
            # check if the current state is a final state
            if cur_state in dfa.F:
                last_accepted_state = cur_state
                last_accepted_state_j = j + 1;

            # check if we are in sink
            elif cur_state == SINK_STATE:
                # check if we have a last accepted state
                if last_accepted_state is not None and last_accepted_state_j != -1:
                    # find which token this final state belongs to
                    for entry in self.t:
                        # get NFA
                        nfa = entry[2]
                        
                        # get final states
                        final_states = nfa.F
                        
                        # check if our last accepted state is inside
                        if final_states.intersection(last_accepted_state):
                            # found lexeme, add it with token
                            found_lexeme = True
                            
                            l.append((entry[1], word[i: last_accepted_state_j]))
                            
                            # reposition indexes
                            i = last_accepted_state_j
                            j = i
                            
                            # reset accepted state info
                            last_accepted_state = None
                            last_accepted_state_j = -1
                            
                            # reset DFA
                            cur_state = dfa.q0
                            
                            # first match, break out the for
                            break
                
                # reached sink with no match
                else:
                    # process line number, character [j] caused the sink
                    line = word.count("\n", 0, j)
                    
                    # check if we are at the end of the word
                    if j == len(word):
                        # error
                        return [("", f"No viable alternative at character EOF, line {line}")]

                    else:
                        # process absolute position of character in the whole line
                        col = 0
                        
                        # get last newline before j
                        last_newline = word.rfind("\n", 0, j)
                        
                        # if it doesn't exist then col is j
                        if last_newline == -1:
                            col = j
                        else:
                            # compute spaces from newline to j
                            col = j - last_newline - 1
                            
                        return [("", f"No viable alternative at character {col}, line {line}")]
                    
                        
            # if we found lexeme everything is in place for the next one  
            if found_lexeme:
                continue
                            
            # go forward
            j += 1
    
        return l
