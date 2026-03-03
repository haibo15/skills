function getPosts() {
    var posts = [];
    var articles = document.querySelectorAll('article');
    articles.forEach(function(article) {
        try {
            var text = article.innerText.substring(0, 300).replace(/\n/g, ' ');
            var link = article.querySelector('a[href*="/7143769715/"]');
            var id = link ? link.href.match(/\/7143769715\/(\d+)/)[1] : '';
            var time = article.querySelector('a[href*="/7143769715/"]');
            if(id) posts.push({id: id, text: text});
        } catch(e) {}
    });
    return posts;
}
getPosts();
