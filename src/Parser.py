from .Lexer import Lexer
from .Grammar import Grammar

class Parser():
    def __init__(self, lexer: Lexer, grammar: Grammar) -> None:
        self.lexer = lexer
        self.grammar = grammar

    
    def parse(self, input: str) -> str:
        # run input through lexer
        tokens = self.lexer.lex(input)
        
        # return lexer error if there's one
        if tokens[0][0] == "":
            return tokens[0][1]
        
        # filter spaces
        filtered_tokens: list[tuple[str, str]] = []
        
        for elem in tokens:
            if elem[0] != "SPACE":
                filtered_tokens.append(elem)
                
        # run through parser
        tree = self.grammar.cykParse(filtered_tokens)
        
        # show tree
        if tree is not None:
            return tree.to_string()
        
        return "shouldn't get here..."
    
        
