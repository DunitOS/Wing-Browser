"""Verify extracted policy blocks and the legacy call/reply order are unchanged.
This is source comparison, not a WebKit runtime or full compiler test.
Usage: python3 check-refactor.py <preimage directory> <patched directory>
"""
from pathlib import Path
import sys
a,b=map(Path,sys.argv[1:])
def file(root,rel):return (root/'Source/WebKit'/rel).read_text()
def extract(s,start,end):
 i=s.index(start);j=s.index(end,i);return s[i:j]
prox='UIProcess/Network/NetworkProcessProxy.cpp'
old,new=file(a,prox),file(b,prox)
st='    NetworkProcessConnectionParameters parameters;'
en='    sendWithAsyncReply(Messages::NetworkProcess::CreateNetworkConnectionToWebProcess'
block=extract(old,st,en)
helper=extract(new,st,'    return parameters;')
assert helper==block
sig='NetworkProcessConnectionParameters NetworkProcessProxy::connectionParametersForWebProcess(WebProcessProxy& webProcessProxy)\n{\n'
assert new.replace(sig+helper+'    return parameters;\n}\n\n','',1).replace('    auto parameters = connectionParametersForWebProcess(webProcessProxy);\n',block,1)==old
net='NetworkProcess/NetworkProcess.cpp'
old,new=file(a,net),file(b,net)
start='    auto& allowedFirstParties = '
end='    CheckedPtr storage = storageSession(sessionID);'
creation=extract(old,start,end)
creation_after=extract(new,start,'    return connection;')
assert creation_after.replace('WTF::move(serverIdentifier)','WTF::move(connectionIdentifiers->server)')==creation
stage='    connection->setOnLineState('
stage_end='\n}\n\nvoid NetworkProcess::sharedPreferencesForWebProcessDidChange'
finish=extract(old,stage,stage_end)
finish_after=extract(new,stage,'\n}\n\nvoid NetworkProcess::createNetworkConnectionToWebProcess')
assert finish_after==finish
signature='Ref<NetworkConnectionToWebProcess> NetworkProcess::registerWebProcessConnection(ProcessIdentifier identifier, PAL::SessionID sessionID, NetworkProcessConnectionParameters& parameters, IPC::Connection::Identifier&& serverIdentifier)\n{\n'
completion='void NetworkProcess::completeWebProcessConnectionRegistration(ProcessIdentifier identifier, PAL::SessionID sessionID, NetworkProcessConnectionParameters& parameters, Ref<NetworkConnectionToWebProcess>&& connection)\n{\n'
reconstructed=new.replace(signature+creation_after+'    return connection;\n}\n\n','',1).replace(completion+finish_after+'\n}\n\n','',1).replace('    auto connection = registerWebProcessConnection(identifier, sessionID, parameters, WTF::move(connectionIdentifiers->server));\n\n',creation,1).replace('    completeWebProcessConnectionRegistration(identifier, sessionID, parameters, WTF::move(connection));',finish,1)
assert reconstructed==old
print('PASS: UI parameters, registered connection/cookie policy, page identifiers, CORS/storage registration and legacy completion ordering unchanged at source level')
