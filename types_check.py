import buffer_post as b, json
Q="query($n:String!){__type(name:$n){kind inputFields{name type{kind name ofType{kind name ofType{kind name ofType{kind name}}}}} enumValues{name}}}"
for n in ["CreatePostInput","AssetInput","VideoAssetInput","AssetsInput","SchedulingType","PostType"]:
    print("TYPE",n,json.dumps(b.ask(Q,n=n)["__type"])[:1500])
