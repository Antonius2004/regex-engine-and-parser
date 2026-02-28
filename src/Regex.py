import string
from typing import Any, List
from .NFA import NFA
from abc import ABC, abstractmethod

EPSILON = ''

def remap_nfa_states(nfa: NFA[int], offs: int):
    # remap states with offs
    K_new = {s + offs for s in nfa.K}
    
    # remap init state with offs
    q0_new = nfa.q0 + offs
    
    # remap transitions with offs
    d_new = {}
    for (s1, c), s_set in nfa.d.items():
        d_new[(s1 + offs, c)] = {s2 + offs for s2 in s_set}
            
    # remap final states with offs
    F_new = {s + offs for s in nfa.F}
    
    return K_new, q0_new, d_new, F_new


# regex abstract class to implement different regex types
class Regex(ABC):
    @abstractmethod
    def thompson(self) -> NFA[int]:
        pass

# epsilon regex
# one transition from initial to final state with EPSILON
class Epsilon(Regex):
    def thompson(self) -> NFA[int]:
        # no alphabet
        S = set()
        
        # two states: initial and final
        K = {0, 1}
        
        # initial state
        q0 = 0
        
        # one EPSILON transition from initial to final state
        d = {}
        d[(0, EPSILON)] = {1}
        
        # final state
        F = {1}
        
        return NFA[int](S, K, q0, d, F)
    
# character regex
# one transition from initial to final state with character c
class Char(Regex):
    # class constructor
    def __init__(self, c: str) -> None:
        self.c = c
    
    # thompson for character regex
    def thompson(self) -> NFA[int]:
        # alphabet with single character c
        S = set(self.c)
        
        # two states: initial and final
        K = {0, 1}
        
        # initial state
        q0 = 0
        
        # one transition from initial to final state with character c
        d = {}
        d[(0, self.c)] = {1}
        
        # final state
        F = {1}
        
        return NFA[int](S, K, q0, d, F)

# concatenation regex
# connect nfa1's final state to nfa2's initial state with EPSILON transition
class Concat(Regex):
    # class constructor
    def __init__(self, e1: Regex, e2: Regex) -> None:
        self.e1 = e1
        self.e2 = e2
    
    # thompson for concatenation regex
    def thompson(self) -> NFA[int]:
        # construct nfas for each regex
        n1 = self.e1.thompson()
        n2 = self.e2.thompson()
        
        # rename n2 states relative to highest state n1
        offs = max(n1.K) + 1
        K_new, q0_new, d_new, F_new = remap_nfa_states(n2, offs)
        
        # update n2 with new renamed states
        n2 = NFA[int](n2.S, K_new, q0_new, d_new, F_new)
        
        # unite alphabets, states
        S = n1.S | n2.S
        K = n1.K | K_new
        
        # initial state is n1's initial state
        q0 = n1.q0
        
        # unite transitions and add one EPSILON transition between the 2 nfas
        d = n1.d.copy()
        d.update(n2.d)
        d[(next(iter(n1.F)), EPSILON)] = {n2.q0}
        
        # final state is n2's final state
        F = n2.F
        
        return NFA[int](S, K, q0, d, F)
        
# union regex
# new initial state with EPSILON transitions to both nfas' initial states
# new final state with EPSILON transitions from both nfas' final states
class Union(Regex):
    # class constructor
    def __init__(self, e1: Regex, e2: Regex) -> None:
        self.e1 = e1
        self.e2 = e2
        
    # thompson for union regex
    def thompson(self) -> NFA[int]:
        # construct nfas for each regex
        n1 = self.e1.thompson()
        n2 = self.e2.thompson()
        
        # we need new initial state
        q0 = 0
        
        # update n1 with offset of 1 to account for new initial state
        K_new, q0_new, d_new, F_new = remap_nfa_states(n1, 1)
        n1 = NFA[int](n1.S, K_new, q0_new, d_new, F_new)
        
        # update n2 with offset of max state of n1 + 1
        offs = max(n1.K) + 1
        K_new, q0_new, d_new, F_new = remap_nfa_states(n2, offs)
        n2 = NFA[int](n2.S, K_new, q0_new, d_new, F_new)
        
        # compute new final state after n2 remap
        F = {max(n2.K) + 1}
        
        # unite alphabets, states
        S = n1.S | n2.S
        K = n1.K | n2.K | {q0} | F
        
        # unite transitions and add EPSILON transitions from new initial state
        # to both nfas' initial states and from both nfas' final states to new 
        # final state
        d = n1.d.copy()
        d.update(n2.d)
        d[(q0, EPSILON)] = {n1.q0, n2.q0}
        
        for f in n1.F:
            d[(f, EPSILON)] = F
            
        for f in n2.F:
            d[(f, EPSILON)] = F
            
        # return new nfa
        return NFA[int](S, K, q0, d, F)
        
# star regex
# new initial state with EPSILON transitions to nfa's initial state and new
# final state. Also EPSILON transitions from nfa's final states to nfa's
# initial state and new final state
class Star(Regex):
    # class constructor
    def __init__(self, e1: Regex) -> None:
        self.e1 = e1
        
    # thompson for star regex
    def thompson(self) -> NFA[int]:
        # construct nfa for the regex
        n1 = self.e1.thompson()
        
        # we need new initial and final states
        q0 = 0
        
        # update n1 with offset of 1 to account for new initial state
        K_new, q0_new, d_new, F_new = remap_nfa_states(n1, 1)
        n1 = NFA[int](n1.S, K_new, q0_new, d_new, F_new)
        
        # compute new final state after n1 remap
        F = {max(n1.K) + 1}
        
        # unite alphabets, states
        S = n1.S
        K = n1.K | {q0} | F
        
        # unite transitions and add EPSILON transitions from new initial state
        # to nfa's initial state and new final state. Also add EPSILON
        # transitions from nfa's final states to nfa's initial state and new
        # final state
        d = n1.d.copy()
        d[(q0, EPSILON)] = {n1.q0, next(iter(F))}
        
        for f in n1.F:
            d[(f, EPSILON)] = {n1.q0, next(iter(F))}
        
        # return new nfa
        return NFA[int](S, K, q0, d, F)
    
# check if character is an operator
def is_chr_operator(c: str) -> bool:
    list = ['|', '*', '+', '(', ')', '?']
    return c in list

# check if token is an operator
def is_token_operator(token: str) -> bool:
    list = ["UNION", "STAR", "PLUS", "OPEN_PARENTHESIS", "CLOSE_PARENTHESIS", "QUESTION", "CONCAT"]
    return token in list

# check if token is a unary operator
def is_token_unary_operator(token: str) -> bool:
    list = ["STAR", "PLUS", "QUESTION"]
    return token in list

# check if token is a binary operator
def is_token_binary_operator(token: str) -> bool:
    list = ["UNION", "CONCAT"]
    return token in list

# get operator precedence
def get_operator_precedence(token: str) -> int:
    # unary operators have highest precedence
    if token == "STAR" or token == "PLUS" or token == "QUESTION":
        return 3
    # binary operators
    elif token == "CONCAT":
        return 2
    elif token == "UNION":
        return 1
    else:
        return 0
    
# check if token is a literal (character or EPSILON)
def is_token_literal(token):
    return len(token) == 1 or token == "EPSILON"

# parse input into a list of tokens. Adds explicit CONCAT tokens, handles
# escaped characters and sugars like [a-z], [A-Z], [0-9], and replaces every
# nonescaped operator with its corresponding token (explicit uppercase name)
def tokenize(regex: str):
    # output tokens
    tokens = []
    
    # start parsing
    i = 0
    
    # flag to indicate if next character can be concatenated. The next character
    # can be concatenated if the previous token was a literal or a closing
    # parenthesis or a star, plus or question operator. If the nexr character
    # is a closing parenthesis or union, we remove the flag.
    to_concat = False
    
    while i < len(regex):
        # ignore nonescaped spaces
        if regex[i] == ' ':
            i += 1
            continue
        
        # handle escaped characters
        if regex[i] == '\\' and i + 1 < len(regex):
            # handle concatenation
            if to_concat:
                tokens.append("CONCAT")
            
            # append escaped character
            tokens.append(regex[i + 1])
            
            # set concat flag
            to_concat = True
            
            # jump 2 characters (skip the backslash and the escaped character)
            i += 2
            continue
        
        # handle sugars
        if regex[i] == '[' and i + 4 < len(regex) and regex[i + 2] == '-' \
            and regex[i + 4] == ']':
                
            # handle concatenation
            if to_concat:
                tokens.append("CONCAT")
            
            chars = []
            # handle [a-z]
            if regex[i + 1] == 'a' and regex[i + 3] == 'z':
                chars.extend(string.ascii_lowercase)
                
            # handle [A-Z]
            elif regex[i + 1] == 'A' and regex[i + 3] == 'Z':
                chars.extend(string.ascii_uppercase)
                
            # handle [0-9]
            elif regex[i + 1] == '0' and regex[i + 3] == '9':
                chars.extend(string.digits)
                
            # add tokens for union of all characters in the range in parentheses
            tokens.append("OPEN_PARENTHESIS")
            for c in chars:
                tokens.append(c)
                tokens.append("UNION")
                
            tokens.pop()  # remove last 'UNION'
            
            # close parentheses
            tokens.append("CLOSE_PARENTHESIS")
            
            # set concat flag
            to_concat = True
            
            # jump 5 characters (skip the whole sugar)
            i += 5
            continue
        
        # handle characters
        if not is_chr_operator(regex[i]):
            # handle concatenation
            if to_concat:
                tokens.append("CONCAT")
                
            # append character
            tokens.append(regex[i])
            
            # set concat flag
            to_concat = True
            
            # jump 1 character (skip the current character)
            i += 1
            continue
        
        # handle operators
        if is_chr_operator(regex[i]):
            # handle opening parenthesis
            if regex[i] == '(':
                # handle concatenation
                if to_concat:
                    tokens.append("CONCAT")
                
                # append opening parenthesis
                tokens.append("OPEN_PARENTHESIS")
                
                # after opening parenthesis, we cannot concatenate
                to_concat = False
                
            # handle closing parenthesis
            elif regex[i] == ')':
                tokens.append("CLOSE_PARENTHESIS")
                
                # after closing parenthesis, we can concatenate
                to_concat = True
                
            # handle union operator
            elif regex[i] == '|':
                tokens.append("UNION")
                
                # after union, we cannot concatenate
                to_concat = False
            
            # handle star operator
            elif regex[i] == '*':
                tokens.append("STAR")
                
                # after star, we can concatenate
                to_concat = True
                
            # handle plus operator
            elif regex[i] == '+':
                tokens.append("PLUS")
                
                # after plus, we can concatenate
                to_concat = True
                
            # handle question operator
            elif regex[i] == '?':
                tokens.append("QUESTION")
                
                # after question, we can concatenate
                to_concat = True
                
            # jump 1 character (skip the current operator)
            i += 1
            continue
        
    return tokens

# parser functions that returns tree of Regex objects
# 3 main steps:
# 1. tokenize input regex string
# 2. shunting yard algorithm to convert infix tokens to postfix notation
# 3. build regex tree from postfix tokens
def parse_regex(regex: str) -> Regex:
    # get tokens from regex (add explicit concataentation, handle escaped 
    # characters, sugars)
    tokens = tokenize(regex)
                
    # shunting yard algorithm to turn tokens into postfix notation                
    out = []  # output stack
    ops = []  # operators stack
    
    i = 0
    while i < len(tokens):
        # get token
        token = tokens[i]
        
        # push every non-operator to out
        if not is_token_operator(token):
            out.append(token)
        
        # push unary operators to ops
        elif is_token_unary_operator(token):
            ops.append(token)
        
        # binary operators should pop to out operators from the top of the stack
        # with higher precedence or equal if they are left associative (UNION,
        # CONCAT)
        elif is_token_binary_operator(token):
            # check top of stack for operators with higher or equal precedence
            top = None
            if len(ops) > 0:
                top = ops[-1] 
            
            if top is not None:
                # get presedence
                stack_precedence = get_operator_precedence(top)
                token_precedence = get_operator_precedence(token)
                
                # pop from stack to output while precedence is higher or equal
                while top is not None and stack_precedence >= token_precedence:
                    out.append(ops.pop())
                    
                    top = None
                    if len(ops) > 0:
                        top = ops[-1]
                        
                    if top is not None:
                        stack_precedence = get_operator_precedence(top)
            
            # add current operator to stack after popping higher/equal precedence
            ops.append(token)
                
        # add open parenthesis to ops
        elif token == "OPEN_PARENTHESIS":
            ops.append(token)
            
        # pop from stack to output until open parenthesis is found
        elif token == "CLOSE_PARENTHESIS":
            top = None
            if len(ops) > 0:
              top = ops[-1]
            
            while top is not None and top != "OPEN_PARENTHESIS":
                out.append(ops.pop())
                top = None
                if len(ops) > 0:
                    top = ops[-1] 
                
            # remove the open parenthesis from stack
            if top == "OPEN_PARENTHESIS":
                ops.pop()
                
        i += 1
        
    # pop all remaining operators from stack to output
    while len(ops) > 0:
        top = ops.pop()
        out.append(top)
        
    # transform postfix notation into regex tree:
    # characters -> push
    # operation -> pop depending on operation
    stack: List[Regex] = []
    for token in out:
        # create char regex and push to stack
        if is_token_literal(token):
            stack.append(Char(token))
            
        # get regex from stack and apply unary operator
        elif is_token_unary_operator(token):
            e = stack.pop()
            
            if token == "PLUS":
                stack.append(Concat(e, Star(e)))
                
            elif token == "STAR":
                stack.append(Star(e))
                
            elif token == "QUESTION":
                stack.append(Union(e, Epsilon()))
                
        # get regexes from stack and apply binary operator
        elif is_token_binary_operator(token):
            e1 = stack.pop()
            e2 = stack.pop()
            
            # left associative
            if token == "CONCAT":
                stack.append(Concat(e2, e1))
                
            elif token == "UNION":
                stack.append(Union(e2, e1))
    
    # return root
    return stack[0]