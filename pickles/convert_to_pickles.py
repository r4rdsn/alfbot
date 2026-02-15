import pickle

'''
from os import walk

for file in list(walk("pickles"))[0][2]:
    if file[-3:] == '.py': continue
    with open("pickles/" + file, 'r') as f:
        data = f.read()
    with open("pickles/" + file, 'wb') as d:
        print(data, d)
        pickle.dump(data, d)
'''

with open("chat_count.pk", 'wb') as d:
    pickle.dump(50, d)
