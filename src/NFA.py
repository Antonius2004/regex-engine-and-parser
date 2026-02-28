from .DFA import DFA

from dataclasses import dataclass
from collections.abc import Callable

EPSILON = ''  # this is how epsilon is represented by the checker in the transition function of NFAs


@dataclass
class NFA[STATE]:
    S: set[str]
    K: set[STATE]
    q0: STATE
    d: dict[tuple[STATE, str], set[STATE]]
    F: set[STATE]

    # find every state reachable by epsilon transitions from given state
    def epsilon_closure(self, state: STATE) -> set[STATE]:
        out: set[STATE] = set()
        out.add(state)
        
        # queue for exploring, start with given state
        queue: list[STATE] = []
        queue.append(state)
        
        # while queue is not empty, keep exploring
        while queue:
            to_explore = queue.pop()
            
            # get every state reachable by epsilon transition from to_explore
            reachable = self.d.get((to_explore, EPSILON), set())
            
            # for every reachable state, if not already in out, add to out and queue
            for eps_trans in reachable:
                if eps_trans not in out:
                    out.add(eps_trans)
                    queue.append(eps_trans)

        return out

    # construct DFA using subset construction algorithm
    def subset_construction(self) -> DFA[frozenset[STATE]]:
        # new states: set of frozen states
        K: set[frozenset[STATE]] = set()
        
        # dict
        d: dict[tuple[frozenset[STATE], str], frozenset[STATE]] = {}
        
        # queue for exploring
        queue: list[frozenset[STATE]] = []

        # compute new initial state by epsilon closuring q0
        dfa_q0 = frozenset(self.epsilon_closure(self.q0))
        
        # add the frozen set to new K and to queue to be explored
        K.add(dfa_q0)
        queue.append(dfa_q0)

        # sink state may or may not exist - create only if needed
        sink_state: frozenset[STATE] | None = None

        while queue:
            # get state set in line
            states = queue.pop()
            
            # compute next states for every char in alphabet per state
            for char in self.S:
                temp: set[STATE] = set()
                
                for state in states:
                    # if transition for state on char exists
                    if (state, char) in self.d:
                        next_states = self.d.get((state, char), set())
                        
                        # epsilon closure each next state and add to temp
                        for next_state in next_states:
                            temp |= self.epsilon_closure(next_state)
                
                if temp:
                    # freeze temp to be used
                    frozen_temp = frozenset(temp)
                    
                    # add transition from dequeued state set to computed states
                    # set on char
                    d[(states, char)] = frozen_temp
                    
                    # add to new states, continue exploring
                    if frozen_temp not in K:
                        K.add(frozen_temp)
                        queue.append(frozen_temp)
                else:
                    # transition to dead state
                    if sink_state is None:
                        sink_state = frozenset()  # empty set represents sink state
                        K.add(sink_state)
                        
                        # add transitions from sink state to itself for all symbols
                        for sink_char in self.S:
                            d[(sink_state, sink_char)] = sink_state
                            
                    d[(states, char)] = sink_state

        
                
        # compute final state: any state that contatins the original final state
        F = set()
        for states in K:
            if self.F.intersection(states):
                F.add(states)

        return DFA(self.S, K, dfa_q0, d, F)                 
                
    def remap_states(self, offs: int) -> tuple['NFA[int]', int]:
        # compute state names
        name_to_nr: dict[STATE, int] = {}
        index = offs
        
        # initial state
        name_to_nr[self.q0] = index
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
        d: dict[tuple[int, str], set[int]] = {}
        for (state, char), next_states in self.d.items():
            d[(name_to_nr[state], char)] = {name_to_nr[s] for s in next_states}
        new_offset = index
        
        return NFA(S, K, q0, d, F), new_offset
        
