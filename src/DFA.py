from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
import pandas as pd
from typing import TypeVar
from functools import reduce

STATE = TypeVar('STATE')

@dataclass
class DFA[STATE]:
    S: set[str]
    K: set[STATE]
    q0: STATE
    d: dict[tuple[STATE, str], STATE]
    F: set[STATE]
    
    def accept(self, word: str) -> bool:
        # move one character at a time
        i = 0
        cur_state = self.q0
        next_state = None
        
        while i < len(word):
            char = word[i]
            next_state = None
            
            # check transition
            if (cur_state, char) in self.d:
                next_state = self.d.get((cur_state, char))
                
            # if transition exists, move to next state
            if next_state != None:
                cur_state = next_state
            else:
                return False
                
            i += 1
            
        return cur_state in self.F
            
    # minimize DFA using table filling method
    def minimize(self) -> 'DFA[int]':
        # first remap states to integers
        remapped_dfa: DFA[int] = self.remap_states(lambda x: x)  # do nothing, remapping is internal
        
        # we'll use table filling method
        states_nr = len(remapped_dfa.K)
        
        # start with a matrix of [states_nr][states_nr] initialised with 0's
        mat = [[0 for _ in range(states_nr)] for _ in range(states_nr)]
        
        # mark  every (final, non-final) pair as distinguishable
        # only work above the primary diagonal
        for i in range(0, states_nr):
            for j in range(i + 1, states_nr):
                # XOR to check if one is final and the other is not
                if (i in remapped_dfa.F) ^ (j in remapped_dfa.F):
                    mat[i][j] = 1
                    
        # if marked is true, we check the table for changes
        marked = True
        
        # check continously until no changes are made to the table
        while marked:
            marked = False
            # iterate through the triangle and mark distinguishable predecesors
            for i in range(0, states_nr):
                for j in range(i + 1, states_nr):
                    # skip already marked pairs
                    if mat[i][j]:
                        continue
                    
                    # for every char in alphabet, check transitions of i and j
                    # if any lead to a marked pair, mark (i, j)
                    for char in remapped_dfa.S:
                        succ_i = remapped_dfa.d.get((i, char))
                        succ_j = remapped_dfa.d.get((j, char))
                        
                        if succ_i is not None and succ_j is not None:
                            # ensure we always look above the diagonal
                            x = min(succ_i, succ_j)
                            y = max(succ_i, succ_j)
                            
                            if mat[x][y]:
                                mat[i][j] = 1
                                marked = True
                                break  # no need to check other characters
           
        # all unmarked pairs are indistinguishable, round them up
        unmarked_pairs = []
        for i in range(0, states_nr):
            for j in range(i + 1, states_nr):
                if not mat[i][j]:
                    unmarked_pairs.append((i, j))
                    
        # min dfa
        min_dfa = remapped_dfa
        new_K = min_dfa.K.copy()
        new_q0 = min_dfa.q0
        new_F = min_dfa.F.copy()
        new_d = min_dfa.d.copy()
        
        # start merging states.
        # new state indices will start from max state + 1
        # for each indistinguishable pair, merge into a new state
        index = max(min_dfa.K) + 1
        while unmarked_pairs:
            # accumulate all states that share indistinguishability with our pair
            # eg. (1, 2), (2, 3) => (1, 2, 3)
            current_pair = unmarked_pairs.pop()
            state_from = {current_pair[0], current_pair[1]}
            
            found_new = True
            while found_new:
                found_new = False
                pairs_to_remove = []
                for pair in unmarked_pairs:
                    if pair[0] in state_from or pair[1] in state_from:
                        # add both states from this pair
                        state_from.add(pair[0])
                        state_from.add(pair[1])
                        pairs_to_remove.append(pair)
                        found_new = True
                        
                # remove redundant pairs
                for pair in pairs_to_remove:
                    unmarked_pairs.remove(pair)
                        
            # remove old states from K
            for state in state_from:
                if state in new_K:
                    new_K.remove(state)
                    
            # add new state to K
            new_K.add(index)
            
            # if q0 is in the merged states, update it
            if new_q0 in state_from:
                new_q0 = index
                
            # if any final state is in the merged states, update F
            if new_F.intersection(state_from):
                # remove old finals
                for state in state_from:
                    if state in new_F:
                        new_F.remove(state)
                
                new_F.add(index)
                
            new_d_temp = {}
            # update transitions
            for (state, char), next_state in new_d.items():
                # if state is from merger, update
                if state in state_from:
                    state = index
                    
                # if next_state is from merger, update
                if next_state in state_from:
                    next_state = index
                    
                new_d_temp[(state, char)] = next_state
                        
            new_d = new_d_temp
            index += 1

        return DFA(remapped_dfa.S, new_K, new_q0, new_d, new_F)
        
    def remap_states[OTHER_STATE](self, f: Callable[[STATE], 'OTHER_STATE']) -> 'DFA[int]':
        # compute state names
        name_to_nr = {}
        index = 0
        
        # initial state
        name_to_nr[f(self.q0)] = index
        index += 1
        
        # all states
        for state in self.K:
            if state != self.q0:
                name_to_nr[state] = index
                index += 1
        
        S = self.S
        K   = {name_to_nr[state] for state in self.K}
        q0  = name_to_nr[self.q0]
        F   = {name_to_nr[state] for state in self.F}
        
        # recompute transitions
        d = {}
        for ((state, char), next_state) in self.d.items():
            d[(name_to_nr[state], char)] = name_to_nr[next_state]
        
        return DFA(S, K, q0, d, F)
    
    